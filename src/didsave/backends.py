"""Language-model backends, chosen by name from config/models.toml.

    backend = load_backend("local_4bit")
    backend.generate(prompt, system=None, max_new_tokens=384) -> str

Every backend answers deterministically (greedy decoding, the same as temperature 0).
Local models are loaded on first use, so creating a backend is cheap.
"""
from __future__ import annotations

import os
import time
import tomllib
from pathlib import Path

from . import SEED

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "config" / "models.toml"
# Model files are kept inside the project folder (on D:), not in the user's home folder.
DEFAULT_HF_HOME = ROOT / ".hf_cache"


def load_config(path: Path = DEFAULT_CONFIG) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"model config not found: {path}")
    with open(path, "rb") as f:
        return tomllib.load(f)


def backend_settings(name: str | None = None, path: Path = DEFAULT_CONFIG) -> tuple[str, dict]:
    cfg = load_config(path)
    name = name or cfg.get("default")
    if not name:
        raise ValueError(f"no backend name given and no default in {path}")
    section = cfg.get(name)
    if not isinstance(section, dict):
        choices = [k for k, v in cfg.items() if isinstance(v, dict)]
        raise ValueError(f"unknown backend {name!r}; {path.name} defines {choices}")
    return name, section


def load_backend(name: str | None = None, path: Path = DEFAULT_CONFIG):
    name, s = backend_settings(name, path)
    kind = s.get("type")
    if kind == "transformers":
        return TransformersBackend(name=name, model=_required(s, "model", name), dtype=s.get("dtype", "bfloat16"),
                                   quantize_4bit=bool(s.get("quantize_4bit", False)),
                                   max_new_tokens=int(s.get("max_new_tokens", 384)))
    if kind == "api":
        provider = _required(s, "provider", name)
        common = {"name": name, "model": _required(s, "model", name), "api_key_env": _required(s, "api_key_env", name),
                  "max_new_tokens": int(s.get("max_new_tokens", 384))}
        if provider == "gemini":
            return GeminiBackend(thinking_level=_required(s, "thinking_level", name), **common)
        if provider == "anthropic":
            return AnthropicBackend(effort=_required(s, "effort", name), **common)
        raise NotImplementedError(
            f"backend {name!r}: provider {provider!r} is not supported (only \"gemini\" and \"anthropic\")")
    raise ValueError(f"backend {name!r} has unknown type {kind!r}")


def _required(section: dict, key: str, name: str) -> str:
    value = str(section.get(key) or "").strip()
    if not value:
        raise ValueError(f'backend {name!r} is missing "{key}" in config/models.toml')
    return value


def chat_messages(prompt: str, system: str | None) -> list[dict]:
    messages = [{"role": "system", "content": system}] if system else []
    return messages + [{"role": "user", "content": prompt}]


class TransformersBackend:
    """A Hugging Face model run on this computer, at released precision or in 4 bits."""

    def __init__(self, name: str, model: str, dtype: str = "bfloat16", quantize_4bit: bool = False,
                 max_new_tokens: int = 384):
        if dtype not in ("bfloat16", "float32"):
            raise ValueError(f'dtype must be "bfloat16" or "float32", got {dtype!r}')
        self.name, self.model_id, self.dtype, self.quantize_4bit = name, model, dtype, quantize_4bit
        self.max_new_tokens = max_new_tokens
        self._model = self._tokenizer = None
        self.load_seconds: float | None = None

    def load(self) -> None:
        if self._model is not None:
            return
        os.environ.setdefault("HF_HOME", str(DEFAULT_HF_HOME))
        import torch
        from transformers import AutoModelForMultimodalLM, AutoTokenizer, BitsAndBytesConfig

        torch.manual_seed(SEED)
        dtype = getattr(torch, self.dtype)
        kwargs = {"dtype": dtype, "device_map": "cpu" if not torch.cuda.is_available() else "auto"}
        if self.quantize_4bit:
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=dtype)
        start = time.perf_counter()
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_id)
        self._model = AutoModelForMultimodalLM.from_pretrained(self.model_id, **kwargs).eval()
        self.load_seconds = time.perf_counter() - start

    def generate(self, prompt: str, system: str | None = None, max_new_tokens: int | None = None) -> str:
        self.load()
        import torch

        inputs = self._tokenizer.apply_chat_template(
            chat_messages(prompt, system), add_generation_prompt=True, enable_thinking=False,
            return_tensors="pt", return_dict=True).to(self._model.device)
        with torch.inference_mode():
            out = self._model.generate(**inputs, max_new_tokens=max_new_tokens or self.max_new_tokens,
                                       do_sample=False)
        new_tokens = out[0, inputs["input_ids"].shape[1]:]
        return self._tokenizer.decode(new_tokens, skip_special_tokens=True).strip()


class GeminiBackend:
    """A Google Gemini model called over the internet (the Interactions API of google-genai).

    Gemini 3.6 and newer ignore temperature, so replies are not guaranteed to repeat exactly;
    a fixed seed is sent, and every reply is cached so the reported numbers can be rebuilt.
    The output limit includes the model's hidden thinking tokens. Token counts of every call
    are appended to results/api_usage/<name>.jsonl so the real cost can be reported.
    """

    load_seconds = 0.0  # nothing to load

    def __init__(self, name: str, model: str, api_key_env: str, thinking_level: str, max_new_tokens: int = 384,
                 usage_path: Path | None = None):
        self.name, self.model_id, self.api_key_env = name, model, api_key_env
        self.thinking_level, self.max_new_tokens = thinking_level, max_new_tokens
        self.usage_path = usage_path or ROOT / "results" / "api_usage" / f"{name}.jsonl"
        self._client = None

    def _connect(self):
        if self._client is None:
            key = os.environ.get(self.api_key_env, "").strip()
            if not key:
                raise RuntimeError(f"backend {self.name!r}: the environment variable {self.api_key_env} is not set")
            from google import genai

            self._client = genai.Client(api_key=key)
        return self._client

    def generate(self, prompt: str, system: str | None = None, max_new_tokens: int | None = None) -> str:
        import json

        kwargs = {"model": self.model_id, "input": prompt,
                  "generation_config": {"max_output_tokens": max_new_tokens or self.max_new_tokens,
                                        "thinking_level": self.thinking_level, "seed": SEED}}
        if system:
            kwargs["system_instruction"] = system
        interaction = self._connect().interactions.create(**kwargs)
        status = str(interaction.status)
        # "incomplete" means the output limit was reached; the (possibly empty) text is
        # returned and then scored like any other reply. Any other status is an error.
        if status not in ("completed", "incomplete"):
            raise RuntimeError(f"backend {self.name!r}: Gemini returned status {status!r}")
        u = interaction.usage
        self.usage_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.usage_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"model": self.model_id, "status": status,
                                "input_tokens": getattr(u, "total_input_tokens", None),
                                "output_tokens": getattr(u, "total_output_tokens", None),
                                "thought_tokens": getattr(u, "total_thought_tokens", None)}) + "\n")
        return (interaction.output_text or "").strip()


class AnthropicBackend:
    """An Anthropic Claude model called over the internet (the Messages API of the anthropic package).

    Current Claude models accept no temperature, and on claude-opus-5-5 thinking cannot be
    switched off; the effort setting is the only control. The output limit includes the
    hidden thinking tokens. No refusal fallback is used, so every reply comes from the one
    configured model; a refusal comes back as an (unreadable) reply. Token counts and the
    stop reason of every call are appended to results/api_usage/<name>.jsonl.
    """

    load_seconds = 0.0  # nothing to load

    def __init__(self, name: str, model: str, api_key_env: str, effort: str, max_new_tokens: int = 384,
                 usage_path: Path | None = None):
        self.name, self.model_id, self.api_key_env = name, model, api_key_env
        self.effort, self.max_new_tokens = effort, max_new_tokens
        self.usage_path = usage_path or ROOT / "results" / "api_usage" / f"{name}.jsonl"
        self._client = None

    def _connect(self):
        if self._client is None:
            key = os.environ.get(self.api_key_env, "").strip()
            if not key:
                raise RuntimeError(f"backend {self.name!r}: the environment variable {self.api_key_env} is not set")
            import anthropic

            self._client = anthropic.Anthropic(api_key=key)
        return self._client

    def generate(self, prompt: str, system: str | None = None, max_new_tokens: int | None = None) -> str:
        import json

        kwargs = {"model": self.model_id, "max_tokens": max_new_tokens or self.max_new_tokens,
                  "output_config": {"effort": self.effort},
                  "messages": [{"role": "user", "content": prompt}]}
        if system:
            kwargs["system"] = system
        response = self._connect().messages.create(**kwargs)
        u = response.usage
        self.usage_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.usage_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"model": self.model_id, "stop_reason": response.stop_reason,
                                "input_tokens": u.input_tokens, "output_tokens": u.output_tokens}) + "\n")
        # thinking blocks are skipped; "max_tokens" or "refusal" replies are returned as they are
        # and then scored like any other reply
        return "".join(b.text for b in response.content if b.type == "text").strip()
