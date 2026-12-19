import json
from didsave.checkers.llm_v2 import (ChecklistV2Checker, SimpleV2Checker, quote_in_text, template_for,
                                     load_templates, make_v2_checker)

SCREEN = 'Window "notice - Word"\n  Button "Save"\n  Document "Meeting moved to Friday."'


class Fake:
    def __init__(self, replies):
        self.replies, self.prompts = list(replies), []

    def generate(self, prompt, system=None, max_new_tokens=None):
        self.prompts.append(prompt)
        return self.replies.pop(0)


def test_quote_matching():
    assert quote_in_text('window "notice   - word"', SCREEN)
    assert quote_in_text('Window "notice ... Word"', SCREEN)
    assert not quote_in_text('Window "report - Word"', SCREEN)
    assert not quote_in_text("", SCREEN)


def test_template_selection():
    t = load_templates()
    assert template_for("Word", t)[0] == "document_save"
    assert template_for("Chrome, Word", t)[0] == "document_save"
    assert template_for("Mouse settings", t)[0] == "settings_apply"
    assert template_for("Calculator", t)[0] == "generic"


def _checklist(tmp_path, verify_reply, plan=("the title contains notice",)):
    plan_reply = json.dumps({"items": list(plan)})
    fake = Fake([plan_reply, verify_reply])
    return ChecklistV2Checker(fake, checklist_dir=tmp_path), fake


def test_done_needs_found_quotes(tmp_path):
    v = json.dumps({"items": [{"item": 1, "verdict": "satisfied", "quote": 'Window "notice - Word"'},
                              {"item": 2, "verdict": "satisfied", "quote": 'Window "notice - Word"'}]})
    c, _ = _checklist(tmp_path, v)
    assert c.check("Save notice", SCREEN, app="Word", task_id="C/x")["verdict"] == "done"


def test_unfound_quote_becomes_cant_tell(tmp_path):
    v = json.dumps({"items": [{"item": 1, "verdict": "satisfied", "quote": "invented line"},
                              {"item": 2, "verdict": "satisfied", "quote": 'Window "notice - Word"'}]})
    c, _ = _checklist(tmp_path, v)
    r = c.check("Save notice", SCREEN, app="Word", task_id="C/y")
    assert r["verdict"] == "cant_tell" and r["items"][0]["verdict"] == "cant_tell"


def test_violation_wins(tmp_path):
    v = json.dumps({"items": [{"item": 1, "verdict": "cant_tell", "quote": ""},
                              {"item": 2, "verdict": "violated", "quote": 'Button "Save"'}]})
    c, _ = _checklist(tmp_path, v)
    r = c.check("Save notice", SCREEN, app="Word", task_id="C/z")
    assert r["verdict"] == "not_done" and r["reason"].startswith("COMMIT")


def test_not_visible_item_cannot_pass(tmp_path):
    v = json.dumps({"items": [{"item": 1, "verdict": "satisfied", "quote": 'Window "notice - Word"'},
                              {"item": 2, "verdict": "satisfied", "quote": 'Window "notice - Word"'}]})
    c, _ = _checklist(tmp_path, v, plan=("OUTCOME NOT VISIBLE: the PDF file exists",))
    assert c.check("Export", SCREEN, app="Word", task_id="C/w")["verdict"] == "cant_tell"


def test_checklist_is_stored_and_reused(tmp_path):
    v = json.dumps({"items": [{"item": 1, "verdict": "satisfied", "quote": 'Window "notice - Word"'},
                              {"item": 2, "verdict": "satisfied", "quote": 'Window "notice - Word"'}]})
    c, fake = _checklist(tmp_path, v)
    c.check("Save notice", SCREEN, app="Word", task_id="C/s")
    fake.replies.append(v)
    c.check("Save notice", SCREEN, app="Word", task_id="C/s")
    assert sum("write a short checklist" in p for p in fake.prompts) == 1
    assert (tmp_path / "v2" / "C" / "s.json").is_file()


def test_bad_reply_retried_then_cant_tell(tmp_path):
    c, fake = _checklist(tmp_path, "not json")
    fake.replies.append("still not json")
    r = c.check("Save notice", SCREEN, app="Word", task_id="C/b")
    assert r["verdict"] == "cant_tell" and r["bad_reply"]


def test_simple_v2_three_answers():
    for reply, want in [('{"finished": "yes"}', "done"), ('{"finished": "no", "reason": "x"}', "not_done"),
                        ('{"finished": "cannot tell"}', "cant_tell")]:
        assert SimpleV2Checker(Fake([reply])).check("t", SCREEN)["verdict"] == want


def test_ablation_names():
    for n in ["checklist_v2_abl_no_commit", "checklist_v2_abl_no_quote", "simple_v2"]:
        assert make_v2_checker(n, Fake([])).name == n
