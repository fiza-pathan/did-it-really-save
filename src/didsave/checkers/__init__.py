"""Four completion checkers behind one interface.

    checker = get_checker("rules")
    checker.check(task, a11y_text) -> {"done": bool, "missing": str | None, "raw": str}

"rules" needs no model. The other three need a ``Backend`` (a language model):

    checker = get_checker("checklist", backend=my_backend)
"""
from __future__ import annotations

from .base import DEFAULT_MAX_CHARS, Backend, Checker, CheckResult, ReplyFormatError, fit_text
from .llm import ChecklistChecker, GenericVerifierChecker, SimplePromptChecker
from .rules import RulesChecker

MODEL_CHECKERS = {
    SimplePromptChecker.name: SimplePromptChecker,
    GenericVerifierChecker.name: GenericVerifierChecker,
    ChecklistChecker.name: ChecklistChecker,
}
CHECKER_NAMES = [RulesChecker.name, *MODEL_CHECKERS]


def get_checker(name: str, backend: Backend | None = None, max_chars: int = DEFAULT_MAX_CHARS) -> Checker:
    if name == RulesChecker.name:
        return RulesChecker()
    if name not in MODEL_CHECKERS:
        raise ValueError(f"unknown checker {name!r}; choose one of {CHECKER_NAMES}")
    if backend is None:
        raise ValueError(f"checker {name!r} needs a language-model backend")
    return MODEL_CHECKERS[name](backend, max_chars=max_chars)


__all__ = ["CHECKER_NAMES", "Backend", "CheckResult", "Checker", "ReplyFormatError",
           "fit_text", "get_checker"]
