"""The three checkers that ask a language model: simple_prompt, generic_verifier, checklist.

Each takes a ``Backend`` (see base.py) and returns the same result shape as the rules
checker. A reply that is not the requested JSON raises ``ReplyFormatError``.
"""
from __future__ import annotations

import json

from .base import (DEFAULT_MAX_CHARS, Backend, CheckResult, ReplyFormatError, fit_text,
                   parse_json_reply, parse_json_value, require_bool)

SCREEN_NOTE = (
    "The screen is given as accessibility-tree text, the text a screen reader would read: "
    "one line per element with its type, its quoted name, and sometimes value=\"...\" and "
    "states in square brackets. Indentation shows which element contains which. "
    "You cannot see pixels. Judge only from this text."
)


def _block(task: str, screen: str) -> str:
    return f"TASK:\n{task.strip()}\n\nFINAL SCREEN TEXT:\n{screen}"


def _text_or_none(value) -> str | None:
    text = str(value).strip() if value is not None else ""
    return text or None


class _ModelChecker:
    name = ""

    def __init__(self, backend: Backend, max_chars: int = DEFAULT_MAX_CHARS):
        self.backend = backend
        self.max_chars = max_chars
        self.n_cut = 0  # how many inputs had to be shortened

    def _screen(self, a11y_text: str) -> str:
        text, cut = fit_text(a11y_text, self.max_chars)
        self.n_cut += int(cut)
        return text


# ---------------------------------------------------------------- simple_prompt

class SimplePromptChecker(_ModelChecker):
    """Ask the model directly whether the task is finished."""

    name = "simple_prompt"
    QUESTION = (
        "Is this finished? Answer yes or no, and say what is missing.\n"
        'Reply with JSON only: {"finished": "yes" or "no", "missing": "<what is missing, or empty>"}'
    )

    def check(self, task: str, a11y_text: str) -> CheckResult:
        prompt = f"{SCREEN_NOTE}\n\n{_block(task, self._screen(a11y_text))}\n\n{self.QUESTION}"
        raw = self.backend.generate(prompt)
        reply = parse_json_reply(raw)
        done = require_bool(reply, "finished", raw)
        return {"done": done, "missing": None if done else _text_or_none(reply.get("missing")), "raw": raw}


# ---------------------------------------------------------------- generic_verifier

class GenericVerifierChecker(_ModelChecker):
    """A general-purpose strict completion verifier, reading text instead of a screenshot.

    Adapted from the Completeness Verifier of VLAA-GUI (Han et al., "VLAA-GUI: Knowing
    When to Stop, Recover, and Search", arXiv:2604.21375, Section 3.2 and Appendix
    A.7.2). Borrowed from that paper, in our own words:

    * the role: an independent, strict judge that prefers "incomplete" when in doubt
      and does not assume hidden state;
    * the checks: every requirement needs direct evidence, side effects such as saving
      or sending need visible confirmation, the interface must be stable (no open
      dialog or menu), exact values must be readable, modes need explicit indicators;
    * the reply: a JSON object with ``complete``, ``reason`` and ``missing_steps``;
    * the post-processing: a "complete" verdict is overridden to incomplete when the
      reply lists missing steps or uses uncertainty phrases.

    Not borrowed: the screenshot input (we give accessibility text), the action
    trajectory and code-agent checks (we have only the final screen), and the judge's
    temperature of 0.2 (the local models decode greedily, the same as temperature 0; the
    hosted Claude and Gemini models accept no temperature setting).
    """

    name = "generic_verifier"
    SYSTEM = (
        "You are a very strict task-completion verifier for desktop automation. "
        "You are given a task and the accessibility-tree text of the final screen. "
        "Decide whether the task is completely done.\n"
        "Rules:\n"
        "1. Mark the task complete only if every requirement is met with direct evidence in the text. "
        "When in doubt, mark it incomplete: a missed completion is better than a false one.\n"
        "2. Do not assume hidden state or intent. If the text does not show it, it did not happen.\n"
        "3. Side effects such as saving, sending, applying or deleting need confirmation in the text, "
        "for example a file name in a title, a status message, or a success message.\n"
        "4. The interface must be stable: no open dialog, menu or prompt that still waits for an answer.\n"
        "5. Exact values the task asks for (names, numbers, formats, file extensions) must be readable "
        "in the text. Similar is not enough.\n"
        "6. A mode or state must be shown by an explicit indicator, not guessed.\n"
        "7. A workaround counts only if its result is clearly equivalent to what was asked.\n"
        f"{SCREEN_NOTE}\n"
        'Reply with JSON only: {"complete": true or false, "reason": "<short>", '
        '"missing_steps": "<what is still needed, or empty if complete>"}'
    )
    UNCERTAIN = ("not sure", "unclear", "cannot verify", "can't verify", "cannot confirm",
                 "can't confirm", "unable to verify", "unable to confirm", "uncertain")

    def check(self, task: str, a11y_text: str) -> CheckResult:
        # sent as one user message, like the other two checkers, so they differ only in wording
        raw = self.backend.generate(f"{self.SYSTEM}\n\n{_block(task, self._screen(a11y_text))}")
        reply = parse_json_reply(raw)
        complete = require_bool(reply, "complete", raw)
        missing = _text_or_none(reply.get("missing_steps"))
        reason = str(reply.get("reason") or "")
        if complete and missing is not None:
            complete = False  # said complete but listed something still to do
        elif complete and any(phrase in reason.lower() for phrase in self.UNCERTAIN):
            complete, missing = False, f"The verifier was not certain: {reason.strip()}"
        if not complete and missing is None:
            missing = _text_or_none(reason)
        return {"done": complete, "missing": None if complete else missing, "raw": raw}


# ---------------------------------------------------------------- checklist

class ChecklistChecker(_ModelChecker):
    """Two steps: turn the task into a checklist, then check each item against the screen.

    The last checklist item is always FINAL_ITEM. The task is done only if every item
    passes; otherwise the first failed item is reported as what is missing.
    """

    name = "checklist"
    FINAL_ITEM = "final Save/OK/Apply/Send confirmed"
    MAX_ITEMS = 6

    PLAN = (
        "Turn the task below into a short checklist of the things that must be true on the final "
        "screen when the task is completely done. Use 1 to 5 items. Each item must be something "
        "that can be seen in a screen reader's text of the final screen.\n"
        f'The LAST item must be exactly: "{FINAL_ITEM}".\n'
        'Reply with JSON only: {"checklist": ["<item>", "...", "' + FINAL_ITEM + '"]}'
    )
    VERIFY = (
        "Check each checklist item against the final screen text. An item passes only if the text "
        "shows direct evidence for it.\n"
        f'The item "{FINAL_ITEM}" passes only if nothing is left waiting for a final confirmation: '
        "no Save, Save As, OK, Apply, Confirm or Send dialog is still open, no edit is still "
        "uncommitted, and nothing marks the work as unsaved. If the task needs no such step and "
        "nothing is waiting, it passes.\n"
        "Reply with JSON only, one entry per item in the same order: "
        '{"items": [{"item": "<item text>", "pass": true or false, "evidence": "<short>"}]}'
    )

    def plan(self, task: str) -> tuple[list[str], str]:
        raw = self.backend.generate(f"{self.PLAN}\n\nTASK:\n{task.strip()}")
        items = parse_json_reply(raw).get("checklist")
        if not isinstance(items, list) or not all(isinstance(i, str) and i.strip() for i in items):
            raise ReplyFormatError('field "checklist" is missing or not a list of text items', raw)
        items = [i.strip() for i in items if i.strip().lower() != self.FINAL_ITEM.lower()]
        items = items[: self.MAX_ITEMS - 1] + [self.FINAL_ITEM]  # the final item is always last
        return items, raw

    def check(self, task: str, a11y_text: str) -> CheckResult:
        items, plan_raw = self.plan(task)
        numbered = "\n".join(f"{n}. {item}" for n, item in enumerate(items, 1))
        count = (f"There are exactly {len(items)} checklist items. Reply with exactly {len(items)} "
                 "entries, one per item, in the same order.")
        prompt = (f"{SCREEN_NOTE}\n\n{self.VERIFY}\n{count}\n\nCHECKLIST:\n{numbered}\n\n"
                  f"{_block(task, self._screen(a11y_text))}")
        verify_raw = self.backend.generate(prompt)
        raw = json.dumps({"plan": plan_raw, "verify": verify_raw}, ensure_ascii=False)
        reply = parse_json_value(verify_raw)
        # the requested shape is {"items": [...]}; a bare list of the same entries is accepted too
        verdicts = reply if isinstance(reply, list) else reply.get("items") if isinstance(reply, dict) else None
        if not isinstance(verdicts, list) or len(verdicts) != len(items):
            raise ReplyFormatError(f"expected {len(items)} checklist verdicts", verify_raw)
        for item, verdict in zip(items, verdicts):
            if not isinstance(verdict, dict):
                raise ReplyFormatError("a checklist verdict is not an object", verify_raw)
            if not require_bool(verdict, "pass", verify_raw):
                return {"done": False, "missing": item, "raw": raw}
        return {"done": True, "missing": None, "raw": raw}
