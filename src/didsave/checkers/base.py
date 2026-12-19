"""Shared pieces for every checker: the result shape, the model interface, long-text handling."""
from __future__ import annotations

import json
import logging
from typing import Protocol, TypedDict

log = logging.getLogger("didsave.checkers")

# Longest screen text handed to a language model, in characters. Longer text is cut.
DEFAULT_MAX_CHARS = 24_000
# Share of the kept text taken from the start; the rest comes from the end. The end
# gets more because the final screen is the last thing in a multi-snapshot text.
HEAD_SHARE = 0.4


class CheckResult(TypedDict):
    done: bool
    missing: str | None
    raw: str


class Backend(Protocol):
    """A language model. Implementations must be deterministic (temperature 0)."""

    def generate(self, prompt: str, system: str | None = None, max_new_tokens: int = 512) -> str:
        ...


class Checker(Protocol):
    name: str

    def check(self, task: str, a11y_text: str) -> CheckResult:
        ...


class ReplyFormatError(ValueError):
    """The model's reply was not the JSON the prompt asked for."""

    def __init__(self, message: str, raw: str):
        super().__init__(f"{message}. Reply was: {raw[:300]!r}")
        self.raw = raw


def fit_text(text: str, max_chars: int = DEFAULT_MAX_CHARS) -> tuple[str, bool]:
    """Return ``(text, was_cut)``. Text longer than ``max_chars`` keeps its start and end.

    Cuts fall on line boundaries and the gap is marked with one line saying how much
    was left out. Every cut is logged.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    if len(text) <= max_chars:
        return text, False
    head_budget = int(max_chars * HEAD_SHARE)
    tail_budget = max_chars - head_budget
    head = text[:head_budget]
    tail = text[len(text) - tail_budget:]
    if "\n" in head:
        head = head[: head.rfind("\n")]
    if "\n" in tail:
        tail = tail[tail.find("\n") + 1:]
    omitted = len(text) - len(head) - len(tail)
    log.warning("screen text cut from %d to %d characters", len(text), len(head) + len(tail))
    return f"{head}\n[... {omitted} characters omitted ...]\n{tail}", True


def parse_json_value(raw: str) -> dict | list:
    """Read the first JSON object or list in a model reply (code fences around it are fine)."""
    starts = [i for i in (raw.find("{"), raw.find("[")) if i != -1]
    if not starts:
        raise ReplyFormatError("no JSON in the reply", raw)
    try:
        value, _ = json.JSONDecoder().raw_decode(raw[min(starts):])
    except json.JSONDecodeError as e:
        raise ReplyFormatError(f"reply is not valid JSON ({e.msg})", raw) from e
    return value


def parse_json_reply(raw: str) -> dict:
    """Read the first JSON object in a model reply. Raises ReplyFormatError if there is none."""
    start = raw.find("{")
    if start == -1:
        raise ReplyFormatError("no JSON object in the reply", raw)
    try:
        obj, _ = json.JSONDecoder().raw_decode(raw[start:])
    except json.JSONDecodeError as e:
        raise ReplyFormatError(f"reply is not valid JSON ({e.msg})", raw) from e
    if not isinstance(obj, dict):
        raise ReplyFormatError("reply JSON is not an object", raw)
    return obj


def require_bool(obj: dict, key: str, raw: str) -> bool:
    value = obj.get(key)
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in ("true", "yes"):
        return True
    if isinstance(value, str) and value.strip().lower() in ("false", "no"):
        return False
    raise ReplyFormatError(f'field "{key}" is missing or not true/false', raw)
