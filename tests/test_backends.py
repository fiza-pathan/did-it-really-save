import pytest

from types import SimpleNamespace

from didsave.backends import AnthropicBackend, GeminiBackend, TransformersBackend, backend_settings, chat_messages, load_backend

CONFIG = """
default = "small"

[small]
type = "transformers"
model = "some/model"
dtype = "float32"
quantize_4bit = true
max_new_tokens = 50

[nameless]
type = "transformers"
model = ""

[remote]
type = "api"
provider = ""
model = ""
api_key_env = ""

[gemini]
type = "api"
provider = "gemini"
model = "gemini-x"
api_key_env = "TEST_GEMINI_KEY"
thinking_level = "low"
max_new_tokens = 99

[claude]
type = "api"
provider = "anthropic"
model = "claude-x"
api_key_env = "TEST_CLAUDE_KEY"
effort = "low"
max_new_tokens = 77

[other_api]
type = "api"
provider = "pigeon-post"
model = "m"
api_key_env = "K"
thinking_level = "low"

[odd]
type = "carrier-pigeon"
"""


@pytest.fixture
def cfg(tmp_path):
    path = tmp_path / "models.toml"
    path.write_text(CONFIG, encoding="utf-8")
    return path


def test_default_backend_is_read_from_the_config(cfg):
    backend = load_backend(path=cfg)
    assert isinstance(backend, TransformersBackend)
    assert (backend.name, backend.model_id, backend.dtype, backend.quantize_4bit, backend.max_new_tokens) == (
        "small", "some/model", "float32", True, 50)


def test_creating_a_local_backend_does_not_load_the_model(cfg):
    assert load_backend("small", cfg)._model is None


def test_unknown_names_and_types_are_errors(cfg):
    with pytest.raises(ValueError, match="unknown backend 'big'"):
        backend_settings("big", cfg)
    with pytest.raises(ValueError, match="unknown type"):
        load_backend("odd", cfg)


def test_a_missing_model_name_is_an_error(cfg):
    with pytest.raises(ValueError, match='missing "model"'):
        load_backend("nameless", cfg)


def test_an_api_backend_without_a_provider_is_an_error(cfg):
    with pytest.raises(ValueError, match='missing "provider"'):
        load_backend("remote", cfg)
    with pytest.raises(NotImplementedError, match="pigeon-post"):
        load_backend("other_api", cfg)


class FakeInteractions:
    def __init__(self, status="completed", text="  {\"finished\": \"yes\"}  "):
        self.status, self.text, self.calls = status, text, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        usage = SimpleNamespace(total_input_tokens=120, total_output_tokens=9, total_thought_tokens=30)
        return SimpleNamespace(status=self.status, output_text=self.text, usage=usage)


def gemini_with(fake, tmp_path):
    backend = GeminiBackend("g", "gemini-x", "TEST_GEMINI_KEY", "low", 99, usage_path=tmp_path / "usage.jsonl")
    backend._client = SimpleNamespace(interactions=fake)  # no internet in tests
    return backend


def test_the_gemini_backend_is_read_from_the_config_and_needs_its_key(cfg, monkeypatch):
    backend = load_backend("gemini", cfg)
    assert isinstance(backend, GeminiBackend)
    assert (backend.model_id, backend.api_key_env, backend.thinking_level, backend.max_new_tokens) == (
        "gemini-x", "TEST_GEMINI_KEY", "low", 99)
    monkeypatch.delenv("TEST_GEMINI_KEY", raising=False)
    with pytest.raises(RuntimeError, match="TEST_GEMINI_KEY is not set"):
        backend.generate("hi")


def test_a_gemini_call_sends_the_settings_and_logs_the_tokens(tmp_path):
    fake = FakeInteractions()
    backend = gemini_with(fake, tmp_path)
    assert backend.generate("is it saved?") == '{"finished": "yes"}'
    call = fake.calls[0]
    assert call["model"] == "gemini-x" and call["input"] == "is it saved?" and "system_instruction" not in call
    assert call["generation_config"]["max_output_tokens"] == 99
    assert call["generation_config"]["thinking_level"] == "low"
    assert "temperature" not in call["generation_config"]  # ignored by current Gemini models
    backend.generate("again", system="be strict", max_new_tokens=7)
    assert fake.calls[1]["system_instruction"] == "be strict"
    assert fake.calls[1]["generation_config"]["max_output_tokens"] == 7
    lines = (tmp_path / "usage.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and '"thought_tokens": 30' in lines[0]


def test_a_gemini_reply_cut_by_the_limit_is_returned_but_a_failure_is_an_error(tmp_path):
    assert gemini_with(FakeInteractions("incomplete", None), tmp_path).generate("x") == ""
    with pytest.raises(RuntimeError, match="failed"):
        gemini_with(FakeInteractions("failed"), tmp_path).generate("x")


def test_bad_dtype_is_rejected():
    with pytest.raises(ValueError, match="dtype"):
        TransformersBackend("x", "some/model", dtype="int3")


def test_chat_messages_put_the_system_text_first():
    assert chat_messages("hi", None) == [{"role": "user", "content": "hi"}]
    assert chat_messages("hi", "be strict") == [
        {"role": "system", "content": "be strict"}, {"role": "user", "content": "hi"}]


def test_the_project_config_names_its_models():
    name, settings = backend_settings()
    assert name == "local_full" and settings["model"]
    assert backend_settings("local_4bit")[1]["quantize_4bit"] is True
    assert backend_settings("gemini")[1]["provider"] == "gemini"
    assert backend_settings("claude")[1]["provider"] == "anthropic"


class FakeMessages:
    def __init__(self, stop_reason="end_turn"):
        self.stop_reason, self.calls = stop_reason, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        content = [SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=' {"finished": "no"} ')]
        return SimpleNamespace(content=content, stop_reason=self.stop_reason,
                               usage=SimpleNamespace(input_tokens=200, output_tokens=40))


def claude_with(fake, tmp_path):
    backend = AnthropicBackend("c", "claude-x", "TEST_CLAUDE_KEY", "low", 77, usage_path=tmp_path / "usage.jsonl")
    backend._client = SimpleNamespace(messages=fake)  # no internet in tests
    return backend


def test_the_claude_backend_is_read_from_the_config_and_needs_its_key(cfg, monkeypatch):
    backend = load_backend("claude", cfg)
    assert isinstance(backend, AnthropicBackend)
    assert (backend.model_id, backend.api_key_env, backend.effort, backend.max_new_tokens) == (
        "claude-x", "TEST_CLAUDE_KEY", "low", 77)
    monkeypatch.delenv("TEST_CLAUDE_KEY", raising=False)
    with pytest.raises(RuntimeError, match="TEST_CLAUDE_KEY is not set"):
        backend.generate("hi")


def test_a_claude_call_sends_the_settings_keeps_only_the_text_and_logs_the_tokens(tmp_path):
    fake = FakeMessages()
    backend = claude_with(fake, tmp_path)
    assert backend.generate("is it saved?") == '{"finished": "no"}'  # the thinking block is left out
    call = fake.calls[0]
    assert call["model"] == "claude-x" and call["max_tokens"] == 77 and call["output_config"] == {"effort": "low"}
    assert call["messages"] == [{"role": "user", "content": "is it saved?"}] and "system" not in call
    assert "temperature" not in call and "thinking" not in call and "fallbacks" not in call
    backend.generate("again", system="be strict", max_new_tokens=5)
    assert fake.calls[1]["system"] == "be strict" and fake.calls[1]["max_tokens"] == 5
    lines = (tmp_path / "usage.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and '"stop_reason": "end_turn"' in lines[0] and '"output_tokens": 40' in lines[0]
