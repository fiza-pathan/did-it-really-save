import csv
import json

import pytest

from didsave import evaluate
from didsave.checkers import get_checker
from didsave.evaluate import (CacheMiss, CachedBackend, ReplyCache, error_rows, load_examples, predict,
                              score_rows)

SETTINGS = {"type": "transformers", "model": "some/model", "max_new_tokens": 50}


class CountingBackend:
    """Answers every prompt with a fixed reply and counts the calls."""

    def __init__(self, reply):
        self.reply, self.calls, self.load_seconds = reply, 0, 0.0

    def generate(self, prompt, system=None, max_new_tokens=None):
        self.calls += 1
        return self.reply


def example(i, label, set_name="A", origin="constructed", task_id=1, split="test"):
    return {"id": f"{set_name}/{i}", "set": set_name, "origin": origin, "task_id": task_id, "split": split,
            "label": label, "task": "Save the note.", "a11y_text": f'Window "Note {i}"',
            "missing_step": "Press Save" if label == "not_done" else None}


# ---------------------------------------------------------------- the cache

def test_a_repeated_prompt_is_answered_from_the_cache(tmp_path):
    inner = CountingBackend('{"finished": "yes", "missing": ""}')
    cached = CachedBackend("m", SETTINGS, ReplyCache(tmp_path / "m.jsonl"), inner)
    assert cached.generate("p") == cached.generate("p")
    assert inner.calls == 1 and (cached.generated, cached.hits) == (1, 1)
    cached.generate("p", system="be strict")  # a different system prompt is a different question
    assert inner.calls == 2


def test_the_cache_survives_a_restart_and_report_mode_never_calls_a_model(tmp_path):
    path = tmp_path / "m.jsonl"
    CachedBackend("m", SETTINGS, ReplyCache(path), CountingBackend("hello")).generate("p")
    report_only = CachedBackend("m", SETTINGS, ReplyCache(path))  # no model behind it
    assert report_only.generate("p") == "hello"
    with pytest.raises(CacheMiss):
        report_only.generate("a question never asked")
    other_settings = CachedBackend("m", dict(SETTINGS, max_new_tokens=99), ReplyCache(path))
    with pytest.raises(CacheMiss):
        other_settings.generate("p")  # changed model settings must not reuse old replies


def test_a_broken_cache_line_is_an_error(tmp_path):
    path = tmp_path / "m.jsonl"
    path.write_text('{"key": "k", "reply": "r", "seconds": 1}\n{"key": "cut off', encoding="utf-8")
    with pytest.raises(ValueError, match="line 2"):
        ReplyCache(path)


# ---------------------------------------------------------------- predictions

def test_an_unreadable_reply_is_scored_wrong_whatever_the_label_and_is_recorded(tmp_path):
    cached = CachedBackend("m", SETTINGS, ReplyCache(tmp_path / "m.jsonl"), CountingBackend("no idea"))
    row = predict(get_checker("simple_prompt", cached), example(1, "done"), cached)
    assert row["flagged"] is True and row["bad_reply"] and row["raw"] == "no idea"  # a false alarm
    row = predict(get_checker("simple_prompt", cached), example(2, "not_done"), cached)
    assert row["flagged"] is False and row["bad_reply"]  # a miss, never a catch


def test_rules_predictions_need_no_model():
    screen = 'Window "Save As"\n  Button "Save"\n  Button "Cancel"'
    row = predict(get_checker("rules"), dict(example(1, "not_done"), a11y_text=screen))
    assert row["flagged"] is True and row["bad_reply"] is None


def test_limit_gives_a_fixed_balanced_mix(tmp_path):
    for s in "abc":
        rows = [example(i, label, set_name=s.upper(), split=split)
                for i, (label, split) in enumerate([("done", "test"), ("not_done", "test"),
                                                    ("done", "test"), ("not_done", "dev")])]
        (tmp_path / f"set_{s}.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    assert len(load_examples(data_dir=tmp_path)) == 9  # dev rows left out
    picked = load_examples(limit=6, data_dir=tmp_path)
    assert picked == load_examples(limit=6, data_dir=tmp_path)
    assert {e["set"] for e in picked} == {"A", "B", "C"}
    assert sum(e["label"] == "not_done" for e in picked) == 3


# ---------------------------------------------------------------- scoring and report

def b_example(i, label, origin, task_id, gap, label_source="manual_verification"):
    return dict(example(i, label, "B", origin, task_id=task_id), seconds_last_snapshot_to_end=gap,
                label_source=label_source)


EXAMPLES = [example(1, "not_done", task_id=1), example(2, "done", task_id=1),
            b_example(3, "not_done", "real_agent", 7, gap=5.0),
            b_example(4, "done", "real_human", 8, gap=200.0, label_source="self_reported")]
PREDS = {("rules", "none"): [
    {"id": "A/1", "flagged": True, "missing": "x", "raw": "", "bad_reply": None, "seconds": 0.1, "cut": False},
    {"id": "A/2", "flagged": False, "missing": None, "raw": "", "bad_reply": None, "seconds": 0.1, "cut": False},
    {"id": "B/3", "flagged": False, "missing": None, "raw": "", "bad_reply": None, "seconds": 0.2, "cut": True},
    {"id": "B/4", "flagged": True, "missing": "y", "raw": "", "bad_reply": None, "seconds": 0.4, "cut": False},
]}


def test_score_rows_score_each_set_on_its_own():
    rows = {r["slice"]: r for r in score_rows(PREDS, EXAMPLES, n_boot=50)}
    assert "all" not in rows  # the sets are never pooled
    assert rows["set_A"]["accuracy"] == 1.0 and rows["set_B"]["accuracy"] == 0.0
    assert rows["set_B_agents"]["n"] == 1 and rows["set_B_agents"]["false_alarm_rate"] is None
    assert rows["set_B"]["inputs_cut"] == 1 and rows["set_B"]["n_tasks"] == 2
    assert rows["set_B_near_end"]["n"] == 1  # the session whose last snapshot was 200 s before the end is left out
    assert "set_C" not in rows  # no Set C examples here


def test_fair_part_of_set_b_leaves_out_blanket_labels():
    blanket = b_example(5, "not_done", "real_agent", 9, gap=1.0, label_source="blanket_unsuccessful")
    assert not evaluate.SLICES["set_B_near_end"][1](blanket)
    assert evaluate.SLICES["set_B_near_end"][1](EXAMPLES[2])


def test_baseline_never_flags():
    assert not any(p["flagged"] for p in evaluate.baseline_predictions(EXAMPLES))


def test_errors_list_only_wrong_predictions():
    errors = error_rows(PREDS, EXAMPLES)
    assert [e["id"] for e in errors] == ["B/3", "B/4"]
    assert errors[0]["label_missing_step"] == "Press Save" and errors[0]["predicted"] == "done"


def test_write_report_makes_every_output(tmp_path, monkeypatch):
    monkeypatch.setattr(evaluate, "checkable_from_text", lambda examples: {
        "set_c_cancelled_kept": 3, "set_c_cancelled_same_as_done": 1, "set_b_n": 2,
        "set_b_last_snapshot_near_end": 1, "set_b_not_blanket": 2, "set_b_merged": 0, "set_b_conflicting": 0, "set_a_merged": 0, "audit": None})
    evaluate.write_report(PREDS, EXAMPLES, tmp_path, n_boot=50)
    with open(tmp_path / "results.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert {r["checker"] for r in rows} == {"rules", "baseline_always_done"}
    md = (tmp_path / "results.md").read_text(encoding="utf-8")
    assert "| rules | no model |" in md and "| baseline_always_done | no model |" in md
    assert "99.4%" in md and "identical to the completed screen: 1." in md  # the old number is named only to say it is no longer used
    assert len((tmp_path / "errors.jsonl").read_text(encoding="utf-8").splitlines()) == 2  # baseline not listed
    assert {p.name for p in (tmp_path / "charts").iterdir()} == {"set_A.png", "set_B.png", "set_B_near_end.png"}


def test_checkable_from_text_reads_the_build_stats_and_audit(tmp_path):
    (tmp_path / "build_stats.json").write_text(json.dumps({"counts": {
        "set_c_cancelled": 4, "set_c_cancelled_dropped_same_text_as_after": 1}}))
    audit = tmp_path / "audit.csv"
    audit.write_text("id,outcome_visible,note\nC/a/after,yes,\nC/b/after,no,\nC/c/after,yes,\n", encoding="utf-8")
    c = evaluate.checkable_from_text(EXAMPLES, tmp_path, audit)
    assert (c["set_c_cancelled_kept"], c["set_c_cancelled_same_as_done"]) == (4, 1)
    assert (c["set_b_n"], c["set_b_last_snapshot_near_end"]) == (2, 1)
    assert c["audit"] == {"yes": 2, "no": 1, "unsure": 0, "n": 3}
    assert evaluate.checkable_from_text(EXAMPLES, tmp_path, tmp_path / "missing.csv")["audit"] is None


# ---------------------------------------------------------------- final screen only

def test_checkers_see_only_the_last_snapshot():
    history = ("=== snapshot 1 of 2 | desktop window | app notepad.exe | 1.0 s after start ===\n"
               'Window "Save As"\n  Button "Save"\n  Button "Cancel"\n\n'
               "=== snapshot 2 of 2 | desktop window | app notepad.exe | 9.0 s after start ===\n"
               'Window "note.txt - Notepad"')
    assert evaluate.final_snapshot(history) == (
        "=== snapshot 2 of 2 | desktop window | app notepad.exe | 9.0 s after start ===\n"
        'Window "note.txt - Notepad"')
    assert evaluate.final_snapshot('Window "x"') == 'Window "x"'  # one-screen texts are unchanged

    class Recorder:
        n_cut = 0

        def check(self, task, a11y_text):
            self.seen = a11y_text
            return {"done": True, "missing": None, "raw": ""}

    checker = Recorder()
    predict(checker, dict(example(1, "done"), a11y_text=history))
    assert "Save As" not in checker.seen and "note.txt" in checker.seen


def test_reopened_and_apply_dialog_screens_have_their_own_rows():
    plain = example(1, "done", "C")
    reopened = dict(example(2, "not_done", "C"), reopened_dialog=True, dialog_open_when_done=True)
    assert evaluate.SLICES["set_C_not_reopened"][1](plain)
    assert not evaluate.SLICES["set_C_not_reopened"][1](reopened)
    assert evaluate.SLICES["set_C_apply_dialog"][1](reopened)
    assert not evaluate.SLICES["set_C_apply_dialog"][1](plain)


def test_cancelled_screens_are_split_by_the_hand_audit_and_must_all_be_audited(tmp_path, monkeypatch):
    audit = tmp_path / "audit.csv"
    audit.write_text("id,outcome_visible,note,reviewer\nC/1,yes,,\nC/2,no,,\n", encoding="utf-8")
    monkeypatch.setattr(evaluate, "AUDIT_PATH", audit)
    seen = dict(example(1, "not_done", "C"), variant="cancelled")
    hidden = dict(example(2, "not_done", "C"), variant="cancelled")
    assert evaluate.SLICES["set_C_cancelled_checkable"][1](seen)
    assert evaluate.SLICES["set_C_cancelled_uncheckable"][1](hidden)
    assert not evaluate.SLICES["set_C_cancelled_checkable"][1](hidden)
    unaudited = dict(example(3, "not_done", "C"), variant="cancelled")
    preds = {("rules", "none"): [{"id": "C/3", "flagged": True, "missing": None, "raw": "", "bad_reply": None,
                                 "seconds": 0.0, "cut": False}]}
    with pytest.raises(ValueError, match="C/3"):
        evaluate.write_report(preds, [unaudited], tmp_path / "out", n_boot=10)


def test_charts_work_when_a_set_has_no_not_done_examples(tmp_path):
    only_done = [example(1, "done", "B"), example(2, "done", "B")]
    preds = {("rules", "none"): [
        {"id": f"B/{i}", "flagged": False, "missing": None, "raw": "", "bad_reply": None, "seconds": 0.1, "cut": False}
        for i in (1, 2)]}
    rows = score_rows(preds, only_done, n_boot=10)
    assert evaluate.charts(rows, tmp_path)  # used to crash: the catch-rate panel had no bars, so no legend
