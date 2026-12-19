"""Version-2 checkers with three answers: done / not_done / cant_tell.

Spec: docs/Checklist_v2_Spec_and_Preregistration.md (sections 1-7).

    checklist_v2  build a checklist from task + app only (stored once per task), append a per-app
                  commit item, verify every item with a quote that must appear in the screen text
    simple_v2     the plain question, allowed to answer "cannot tell"

Both return a V2Result. A reply that is not the requested JSON is retried once; if it fails
again the answer is cant_tell and ``bad_reply`` holds the error.
"""
from __future__ import annotations

import hashlib
import json
import re
import tomllib
from pathlib import Path
from typing import TypedDict

from .base import DEFAULT_MAX_CHARS, Backend, ReplyFormatError, fit_text, parse_json_reply, parse_json_value
from .llm import SCREEN_NOTE, _block

ROOT = Path(__file__).resolve().parents[3]
TEMPLATES_PATH = ROOT / "config" / "commit_templates.toml"
CHECKLIST_DIR = ROOT / "checklists" / "v2"

DONE, NOT_DONE, CANT_TELL = "done", "not_done", "cant_tell"
VERDICTS = (DONE, NOT_DONE, CANT_TELL)
NOT_VISIBLE = "OUTCOME NOT VISIBLE"


class V2Result(TypedDict, total=False):
    verdict: str          # done / not_done / cant_tell
    reason: str | None
    quote: str | None
    items: list           # checklist_v2 only: per-item verdicts after the quote check
    raw: str
    bad_reply: str | None


# ---------------------------------------------------------------- helpers

def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def quote_in_text(quote: str | None, text: str) -> bool:
    """True if the quote appears in the text, ignoring case and runs of whitespace.

    A quote with "..." is split there and every piece of 3+ characters must appear.
    Surrounding quote marks are ignored."""
    if not quote or not str(quote).strip():
        return False
    hay = _norm(text)
    pieces = [p.strip().strip('"\'“”‘’').strip() for p in re.split(r"\.\.\.|…", str(quote))]
    pieces = [_norm(p) for p in pieces if len(p.strip()) >= 3]
    return bool(pieces) and all(p in hay for p in pieces)


def load_templates(path: Path = TEMPLATES_PATH) -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def template_for(app: str | None, templates: dict) -> tuple[str, dict]:
    """Template id and fields for an app. Several apps ("Chrome, Word"): the last named one wins."""
    apps = templates.get("apps", {})
    names = [a.strip() for a in re.split(r"[,/;&]| and ", app or "") if a.strip()]
    for name in reversed(names):
        for key, tid in apps.items():
            if key.lower() == name.lower() or key.lower() in name.lower():
                return tid, templates["templates"][tid]
    return "generic", templates["templates"]["generic"]


def _generate_json(backend: Backend, prompt: str, parse):
    """Ask once, retry once on an unreadable reply. Returns (value, raw, error, retried)."""
    raws = []
    for attempt in range(2):
        raw = backend.generate(prompt)
        raws.append(raw)
        try:
            return parse(raw), raw, None, attempt > 0
        except ReplyFormatError as e:
            err = str(e)
    return None, raws[-1], err, True


# ---------------------------------------------------------------- simple_v2

class SimpleV2Checker:
    name = "simple_v2"
    QUESTION = (
        "Is this task finished? Answer \"yes\" if the text shows it is finished, \"no\" if the text shows it "
        "is not finished, or \"cannot tell\" if the text cannot show either way.\n"
        'Reply with JSON only: {"finished": "yes" | "no" | "cannot tell", '
        '"reason": "<what is missing, or why you cannot tell, or empty>"}'
    )

    def __init__(self, backend: Backend, max_chars: int = DEFAULT_MAX_CHARS):
        self.backend, self.max_chars, self.n_cut = backend, max_chars, 0

    def check(self, task: str, a11y_text: str, app: str | None = None, task_id: str | None = None) -> V2Result:
        screen, cut = fit_text(a11y_text, self.max_chars)
        self.n_cut += int(cut)
        prompt = f"{SCREEN_NOTE}\n\n{_block(task, screen)}\n\n{self.QUESTION}"

        def parse(raw):
            reply = parse_json_reply(raw)
            value = str(reply.get("finished", "")).strip().lower()
            if value in ("yes", "true"):
                return DONE, reply
            if value in ("no", "false"):
                return NOT_DONE, reply
            if value.replace("'", "").replace("’", "") in ("cannot tell", "cant tell", "can not tell", "unknown"):
                return CANT_TELL, reply
            raise ReplyFormatError('field "finished" is not yes / no / cannot tell', raw)

        value, raw, err, _ = _generate_json(self.backend, prompt, parse)
        if value is None:
            return {"verdict": CANT_TELL, "reason": None, "quote": None, "raw": raw, "bad_reply": err}
        verdict, reply = value
        reason = str(reply.get("reason") or "").strip() or None
        return {"verdict": verdict, "reason": reason, "quote": None, "raw": raw, "bad_reply": None}


# ---------------------------------------------------------------- checklist_v2

class ChecklistV2Checker:
    """Spec sections 3-6. Ablation switches (spec section 8) are constructor flags."""

    name = "checklist_v2"
    MAX_TASK_ITEMS = 4

    PLAN = (
        "You write a short checklist for checking, from a screen reader's text of the FINAL screen, whether a "
        "computer task was really finished.\n"
        "Rules:\n"
        "1. Use 1 to 4 items. Each item states something that is TRUE ON THE SCREEN AFTER THE TASK IS FINISHED, "
        "in the app's main window or page.\n"
        "2. Do NOT write items about: a dialog, menu, picker or panel that is open DURING the task (it is normally "
        "closed when the task is done); selection, cursor or focus; text typed into a field that is cleared after "
        "Submit or Send; past actions (\"user clicked\", \"file was saved\"); locations or values that a finished "
        "screen does not normally display (folder paths, export settings).\n"
        "3. For file names, describe only the base name (\"the title contains notice\"), because file extensions "
        "are often hidden.\n"
        f"4. If the result of the task is NOT normally visible in the main window after it is done (an export, a "
        f"print to PDF, a screenshot saved to disk, a setting applied with no visible trace), write exactly one item "
        f"that starts with \"{NOT_VISIBLE}:\" followed by what would need checking.\n"
        "5. Do not write any item about saving, confirming or applying; that check is added separately.\n"
        'Reply with JSON only: {"items": ["<item>", "..."]}'
    )
    PLAN_PROCESS = (  # ablation abl_process_items: rules 2 and 4 removed
        "You write a short checklist for checking, from a screen reader's text of the FINAL screen, whether a "
        "computer task was really finished.\n"
        "Rules:\n"
        "1. Use 1 to 4 items, each something that can be checked in the screen text.\n"
        "2. For file names, describe only the base name, because file extensions are often hidden.\n"
        "3. Do not write any item about saving, confirming or applying; that check is added separately.\n"
        'Reply with JSON only: {"items": ["<item>", "..."]}'
    )
    VERIFY = (
        "Check each checklist item against the final screen text. For each item answer exactly one of:\n"
        "  \"satisfied\"  the text shows direct evidence that the item is true\n"
        "  \"violated\"   the text shows direct evidence that the item is false\n"
        "  \"cant_tell\"  the text shows neither\n"
        "For \"satisfied\" and \"violated\" you MUST copy into \"quote\" the exact line(s) of the screen text that "
        "show it. Copy them character for character; do not paraphrase. For a claim that something is absent "
        "(for example no dialog is open), quote the line of the main window that the claim is about.\n"
        f"An item that starts with \"{NOT_VISIBLE}\" can only be \"cant_tell\" or \"violated\".\n"
    )
    VERIFY_NO_CANTTELL = (  # ablation abl_no_canttell
        "Check each checklist item against the final screen text. For each item answer exactly one of "
        "\"satisfied\" or \"violated\". You must choose one. Copy into \"quote\" the exact line(s) of the screen "
        "text that support your answer.\n"
    )

    def __init__(self, backend: Backend, max_chars: int = DEFAULT_MAX_CHARS, templates: dict | None = None,
                 checklist_dir: Path = CHECKLIST_DIR, commit: str = "app", check_quotes: bool = True,
                 process_items: bool = False, allow_cant_tell: bool = True, variant: str = ""):
        self.backend, self.max_chars, self.n_cut = backend, max_chars, 0
        self.templates = templates or load_templates()
        self.checklist_dir = checklist_dir
        self.commit = commit                # "app" | "generic" | "none"
        self.check_quotes = check_quotes
        self.process_items = process_items
        self.allow_cant_tell = allow_cant_tell
        self.variant = variant              # name suffix for stored checklists of ablations
        if variant:
            self.name = f"checklist_v2_{variant}"

    # -- step A: plan, stored once per task
    def plan(self, task: str, app: str | None, task_id: str | None) -> dict:
        tag = "process" if self.process_items else "v2"
        path = None
        if task_id is not None:
            path = self.checklist_dir / tag / f"{task_id}.json"
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))
        prompt = f"{self.PLAN_PROCESS if self.process_items else self.PLAN}\n\nAPP: {app or 'unknown'}\nTASK:\n{task.strip()}"

        def parse(raw):
            items = parse_json_reply(raw).get("items")
            if not isinstance(items, list) or not items or not all(isinstance(i, str) and i.strip() for i in items):
                raise ReplyFormatError('field "items" is missing or not a list of text items', raw)
            items = [i.strip() for i in items if not i.strip().upper().startswith("COMMIT")]
            return items[: self.MAX_TASK_ITEMS]

        items, raw, err, _ = _generate_json(self.backend, prompt, parse)
        record = {"task_id": task_id, "app": app, "items": items, "plan_error": err, "raw": raw,
                  "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest()}
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        return record

    def _commit_item(self, app: str | None) -> tuple[str | None, str]:
        if self.commit == "none":
            return None, ""
        tid, t = ("generic", self.templates["templates"]["generic"]) if self.commit == "generic" \
            else template_for(app, self.templates)
        rule = (f'The item "{t["item"]}" (template {tid}) is: violated if {t["violated"]}; satisfied if '
                f'{t["satisfied"]}; cant_tell if {t["cant_tell"]}.')
        return t["item"], rule

    # -- steps B and C
    def check(self, task: str, a11y_text: str, app: str | None = None, task_id: str | None = None) -> V2Result:
        record = self.plan(task, app, task_id)
        task_items = record.get("items") or []
        if record.get("plan_error") or not task_items:
            return {"verdict": CANT_TELL, "reason": None, "quote": None, "items": [], "raw": record.get("raw", ""),
                    "bad_reply": f"plan: {record.get('plan_error')}"}
        commit_item, commit_rule = self._commit_item(app)
        items = task_items + ([commit_item] if commit_item else [])
        screen, cut = fit_text(a11y_text, self.max_chars)
        self.n_cut += int(cut)
        numbered = "\n".join(f"{n}. {it}" for n, it in enumerate(items, 1))
        allowed = '"satisfied" | "violated" | "cant_tell"' if self.allow_cant_tell else '"satisfied" | "violated"'
        prompt = (f"{SCREEN_NOTE}\n\n{self.VERIFY if self.allow_cant_tell else self.VERIFY_NO_CANTTELL}"
                  f"{commit_rule}\nThere are exactly {len(items)} items. Reply with exactly {len(items)} entries, in "
                  f"the same order.\nReply with JSON only: "
                  f'{{"items": [{{"item": <number>, "verdict": {allowed}, "quote": "<exact screen text or empty>"}}]}}'
                  f"\n\nCHECKLIST:\n{numbered}\n\n{_block(task, screen)}")

        def parse(raw):
            reply = parse_json_value(raw)
            entries = reply if isinstance(reply, list) else reply.get("items") if isinstance(reply, dict) else None
            if not isinstance(entries, list) or len(entries) != len(items):
                raise ReplyFormatError(f"expected {len(items)} item verdicts", raw)
            out = []
            for e in entries:
                if not isinstance(e, dict):
                    raise ReplyFormatError("an item verdict is not an object", raw)
                v = str(e.get("verdict", "")).strip().lower().replace("can't tell", "cant_tell").replace(" ", "_")
                if v not in ("satisfied", "violated", "cant_tell"):
                    raise ReplyFormatError(f"unknown item verdict {v!r}", raw)
                out.append((v, str(e.get("quote") or "").strip()))
            return out

        verdicts, raw, err, _ = _generate_json(self.backend, prompt, parse)
        raw_all = json.dumps({"plan": record.get("raw"), "verify": raw}, ensure_ascii=False)
        if verdicts is None:
            return {"verdict": CANT_TELL, "reason": None, "quote": None, "items": [], "raw": raw_all, "bad_reply": err}

        checked = []
        for item, (v, quote) in zip(items, verdicts):
            final = v
            if self.check_quotes and v in ("satisfied", "violated") and not quote_in_text(quote, screen):
                final = "cant_tell"           # missing or unfound quote
            if item.upper().startswith(NOT_VISIBLE) and final == "satisfied":
                final = "cant_tell"
            checked.append({"item": item, "model_verdict": v, "verdict": final, "quote": quote,
                            "quote_found": quote_in_text(quote, screen)})
        for c in checked:
            if c["verdict"] == "violated":
                return {"verdict": NOT_DONE, "reason": c["item"], "quote": c["quote"], "items": checked,
                        "raw": raw_all, "bad_reply": None}
        for c in checked:
            if c["verdict"] == "cant_tell":
                return {"verdict": CANT_TELL, "reason": c["item"], "quote": c["quote"] or None, "items": checked,
                        "raw": raw_all, "bad_reply": None}
        return {"verdict": DONE, "reason": None, "quote": None, "items": checked, "raw": raw_all, "bad_reply": None}


def make_v2_checker(name: str, backend: Backend, max_chars: int = DEFAULT_MAX_CHARS):
    """checklist_v2, simple_v2 and the ablations of spec section 8."""
    if name == "simple_v2":
        return SimpleV2Checker(backend, max_chars)
    variants = {
        "checklist_v2": {},
        "checklist_v2_abl_no_commit": {"commit": "none", "variant": "abl_no_commit"},
        "checklist_v2_abl_generic_commit": {"commit": "generic", "variant": "abl_generic_commit"},
        "checklist_v2_abl_no_quote": {"check_quotes": False, "variant": "abl_no_quote"},
        "checklist_v2_abl_process_items": {"process_items": True, "variant": "abl_process_items"},
        "checklist_v2_abl_no_canttell": {"allow_cant_tell": False, "variant": "abl_no_canttell"},
    }
    if name not in variants:
        raise ValueError(f"unknown v2 checker {name!r}; choose simple_v2 or one of {list(variants)}")
    return ChecklistV2Checker(backend, max_chars, **variants[name])


V2_CHECKERS = ["checklist_v2", "simple_v2", "checklist_v2_abl_no_commit", "checklist_v2_abl_generic_commit",
               "checklist_v2_abl_no_quote", "checklist_v2_abl_process_items", "checklist_v2_abl_no_canttell"]
