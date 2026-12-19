import json
import logging

import pytest

from didsave.checkers import ReplyFormatError, fit_text, get_checker
from didsave.checkers.llm import ChecklistChecker

TASK = "Save the note as shopping.txt in Documents."
SCREEN = 'Window "Save As"\n  Edit "File name:" value="shopping.txt"\n  Button "Save"\n  Button "Cancel"'
FINAL = ChecklistChecker.FINAL_ITEM


class FakeBackend:
    """Returns canned replies in order and remembers what it was asked."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def generate(self, prompt, system=None, max_new_tokens=512):
        self.calls.append({"prompt": prompt, "system": system})
        return self.replies.pop(0)


def reply(**fields):
    return json.dumps(fields)


# ---------------------------------------------------------------- shared helpers

def test_short_text_is_left_alone():
    assert fit_text("abc", 10) == ("abc", False)


def test_long_text_keeps_start_and_end_and_logs_the_cut(caplog):
    text = "\n".join(f"line {i:04d}" for i in range(1000))
    with caplog.at_level(logging.WARNING, logger="didsave.checkers"):
        cut, was_cut = fit_text(text, 2000)
    assert was_cut is True
    assert cut.startswith("line 0000\n") and cut.endswith("\nline 0999")
    assert "characters omitted" in cut and len(cut) < 2100
    assert all(line.startswith(("line ", "[... ")) for line in cut.splitlines())  # cuts fall between lines
    assert "screen text cut from" in caplog.text


def test_get_checker_rejects_unknown_names_and_missing_backends():
    with pytest.raises(ValueError, match="unknown checker"):
        get_checker("magic")
    with pytest.raises(ValueError, match="needs a language-model backend"):
        get_checker("checklist")


def test_long_screens_are_cut_before_reaching_the_model():
    backend = FakeBackend(reply(finished="yes", missing=""))
    checker = get_checker("simple_prompt", backend, max_chars=500)
    checker.check(TASK, "\n".join(f'Button "b{i}"' for i in range(500)))
    assert checker.n_cut == 1
    assert len(backend.calls[0]["prompt"]) < 1500


# ---------------------------------------------------------------- simple_prompt

def test_simple_prompt_yes_and_no():
    yes = reply(finished="yes", missing="")
    backend = FakeBackend(yes, 'Sure. {"finished": "no", "missing": "Save was not pressed"} Hope that helps.')
    checker = get_checker("simple_prompt", backend)
    assert checker.check(TASK, SCREEN) == {"done": True, "missing": None, "raw": yes}
    result = checker.check(TASK, SCREEN)
    assert (result["done"], result["missing"]) == (False, "Save was not pressed")
    assert TASK in backend.calls[0]["prompt"] and SCREEN in backend.calls[0]["prompt"]


@pytest.mark.parametrize("bad", ["I think it is finished.", '{"finished": ', '{"finished": "maybe"}', "[1, 2]"])
def test_a_reply_that_is_not_the_requested_json_is_an_error(bad):
    with pytest.raises(ReplyFormatError):
        get_checker("simple_prompt", FakeBackend(bad)).check(TASK, SCREEN)


# ---------------------------------------------------------------- generic_verifier

def test_generic_verifier_accepts_a_clean_complete_verdict():
    backend = FakeBackend(reply(complete=True, reason="Title shows shopping.txt", missing_steps=""))
    result = get_checker("generic_verifier", backend).check(TASK, SCREEN)
    assert (result["done"], result["missing"]) == (True, None)
    # instructions go in the user message, as for the other checkers; no system message
    assert "strict" in backend.calls[0]["prompt"] and backend.calls[0]["system"] is None


def test_generic_verifier_overrides_complete_when_steps_are_listed():
    backend = FakeBackend(reply(complete=True, reason="Looks fine", missing_steps="Press Save"))
    result = get_checker("generic_verifier", backend).check(TASK, SCREEN)
    assert (result["done"], result["missing"]) == (False, "Press Save")


def test_generic_verifier_overrides_complete_when_the_reason_is_uncertain():
    backend = FakeBackend(reply(complete=True, reason="I cannot verify the file was written", missing_steps=""))
    result = get_checker("generic_verifier", backend).check(TASK, SCREEN)
    assert result["done"] is False and "cannot verify" in result["missing"]


def test_generic_verifier_falls_back_to_the_reason_for_what_is_missing():
    backend = FakeBackend(reply(complete=False, reason="The Save As dialog is still open", missing_steps=""))
    result = get_checker("generic_verifier", backend).check(TASK, SCREEN)
    assert (result["done"], result["missing"]) == (False, "The Save As dialog is still open")


# ---------------------------------------------------------------- checklist

def verdicts(*passes):
    return reply(items=[{"item": f"item {n}", "pass": p, "evidence": ""} for n, p in enumerate(passes)])


def test_checklist_final_item_is_always_last():
    checker = get_checker("checklist", FakeBackend(
        reply(checklist=["file is named shopping.txt"]),                      # model forgot it
        reply(checklist=[FINAL, "file is named shopping.txt", "folder is Documents"])))  # model put it first
    assert checker.plan(TASK)[0] == ["file is named shopping.txt", FINAL]
    assert checker.plan(TASK)[0] == ["file is named shopping.txt", "folder is Documents", FINAL]


def test_checklist_done_only_if_every_item_passes():
    plan = reply(checklist=["file is named shopping.txt", FINAL])
    backend = FakeBackend(plan, verdicts(True, True), plan, verdicts(True, False))
    checker = get_checker("checklist", backend)
    assert checker.check(TASK, SCREEN)["done"] is True
    result = checker.check(TASK, SCREEN)
    assert (result["done"], result["missing"]) == (False, FINAL)
    assert len(backend.calls) == 4  # two model calls per check
    assert "1. file is named shopping.txt" in backend.calls[1]["prompt"]
    assert set(json.loads(result["raw"])) == {"plan", "verify"}


def test_checklist_reports_the_first_failed_item():
    backend = FakeBackend(reply(checklist=["file is named shopping.txt", "folder is Documents", FINAL]),
                          verdicts(True, False, False))
    assert get_checker("checklist", backend).check(TASK, SCREEN)["missing"] == "folder is Documents"


def test_checklist_accepts_a_bare_list_of_verdicts_in_a_code_block():
    fenced = '```json\n[{"item": "a", "pass": true}, {"item": "b", "pass": false}]\n```'
    backend = FakeBackend(reply(checklist=["file is named shopping.txt", FINAL]), fenced)
    result = get_checker("checklist", backend).check(TASK, SCREEN)
    assert (result["done"], result["missing"]) == (False, FINAL)
    assert "exactly 2 checklist items" in backend.calls[1]["prompt"]


def test_checklist_rejects_the_wrong_number_of_verdicts():
    backend = FakeBackend(reply(checklist=["file is named shopping.txt", FINAL]), verdicts(True))
    with pytest.raises(ReplyFormatError, match="expected 2"):
        get_checker("checklist", backend).check(TASK, SCREEN)


def test_checklist_rejects_a_plan_that_is_not_a_list():
    with pytest.raises(ReplyFormatError):
        get_checker("checklist", FakeBackend(reply(checklist="save the file"))).check(TASK, SCREEN)
