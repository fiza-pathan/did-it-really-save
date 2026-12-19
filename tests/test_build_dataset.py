import collections
import json

import pytest
from conftest import SAVE_AS, node

from didsave import build_dataset as bd
from didsave import raw
from didsave.scrub import name_pattern
from didsave.set_a_candidates import candidates_for, is_save_dialog

NAMES = name_pattern(["Jane Doe", "jdoe"])  # a made-up recorder


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def built(raw_root, review_csv, tmp_path):
    out = tmp_path / "processed"
    report = bd.build(raw_root, review_csv, tmp_path / "no_setc", out)
    return report, out


def test_set_a_makes_one_not_done_and_one_done_per_kept_pair(built):
    report, out = built
    a = read_jsonl(out / "set_a.jsonl")
    assert [(e["id"], e["label"]) for e in a] == [
        ("A/SU/SU1/9/before", "not_done"), ("A/SU/SU1/9/after", "done")]
    before, after = a
    assert before["a11y_text"].startswith('Window "Save As"')
    assert before["missing_step"] == (
        'Final confirmation not done: the "Save As" dialog is still open and Save has not been pressed.')
    assert after["missing_step"] is None
    assert before["origin"] == "constructed" and before["source_session"] == "SU/SU1/9"
    assert before["task"] == "Do task 9."


def test_set_a_drops_and_counts_pairs_with_identical_text(built):
    report, _ = built
    assert report["counts"]["set_a_dropped_identical_text"] == 1
    assert report["counts"]["set_a_pairs"] == 1
    assert report["counts"]["set_a_rejected_in_review"] == 1


def test_set_b_labels_come_from_the_success_flag(built):
    _, out = built
    b = {e["source_session"]: e for e in read_jsonl(out / "set_b.jsonl")}
    assert b["SU/SU1/9"]["label"] == "done"
    assert b["Claude-Sonnet-4.5/Default/9"]["label"] == "not_done"
    assert b["Claude-Sonnet-4.5/Default/9"]["origin"] == "real_agent"
    assert b["Claude-Sonnet-4.5/Default/9"]["label_source"] == "manual_verification"
    assert b["BLVU/BLVU1/10"]["origin"] == "real_human"
    assert b["BLVU/BLVU1/10"]["missing_step"] == "could not find the menu"
    assert b["SU/SU1/9"]["missing_step"] is None


def test_set_b_text_lists_every_snapshot_in_order(built):
    _, out = built
    b = {e["source_session"]: e for e in read_jsonl(out / "set_b.jsonl")}
    text = b["SU/SU1/9"]["a11y_text"]
    assert text.index("snapshot 1 of 2") < text.index('Window "Save As"') < text.index("snapshot 2 of 2")
    assert "10.0 s after start" in text and "30.0 s after start" in text
    assert b["SU/SU1/9"]["n_snapshots"] == 2


def test_set_b_skips_and_counts_sessions_without_snapshots(built):
    report, out = built
    sessions = {e["source_session"] for e in read_jsonl(out / "set_b.jsonl")}
    assert "Qwen3-VL-32B-Instruct/Magnifier/10" not in sessions
    assert report["counts"]["set_b_skipped_no_snapshots"] == 1
    assert len(sessions) == 6


def test_no_task_is_in_both_dev_and_test(built):
    report, out = built
    assert not set(report["dev_tasks"]) & set(report["test_tasks"])
    for name in ("set_a.jsonl", "set_b.jsonl"):
        by_task = {}
        for e in read_jsonl(out / name):
            by_task.setdefault(e["task_id"], set()).add(e["split"])
        assert all(len(v) == 1 for v in by_task.values())


def test_assign_splits_is_deterministic_and_stratified():
    cats = {i: ("web" if i <= 12 else "docs") for i in range(1, 25)}
    first, second = bd.assign_splits(cats), bd.assign_splits(cats)
    assert first == second
    dev = [t for t, sp in first.items() if sp == "dev"]
    assert sum(t <= 12 for t in dev) == 3 and sum(t > 12 for t in dev) == 3
    assert bd.assign_splits(cats, seed=1) != first


def test_limit_reads_only_that_many_sessions(raw_root, review_csv, tmp_path):
    report = bd.build(raw_root, review_csv, tmp_path / "no_setc", tmp_path / "smoke", limit=2)
    assert report["counts"]["sessions_read"] == 2


def test_label_source_marks_blanket_qwen_runs(raw_root):
    s = raw.load_session(raw_root / "Qwen3-VL-32B-Instruct" / "Magnifier" / "10", raw_root)
    assert bd.label_source_of(s) == "blanket_unsuccessful"


def test_missing_step_when_the_dialog_has_no_button_loaded():
    tree = node("WindowControl", "Save As", [node("TitleBarControl", "")])
    assert bd.missing_step_for(tree) == (
        'Final confirmation not done: the "Save As" dialog is still open and has not been confirmed.')


def test_set_c_pairs_and_identical_drop(tmp_path):
    setc = tmp_path / "setc"
    tasks = [
        {"key": "t1", "app": "Notepad", "category": "save", "task": "Save the note.",
         "setup": "s", "final_step": "Press Save."},
        {"key": "t2", "app": "Notepad", "category": "ok", "task": "Other.", "setup": "s", "final_step": "Press OK."},
        {"key": "t3", "app": "Notepad", "category": "ok", "task": "Third.", "setup": "s", "final_step": "Press OK."},
    ]
    setc.mkdir()
    (setc / "tasks.json").write_text(json.dumps(tasks), encoding="utf-8")
    saved = node("WindowControl", "note.txt - Notepad", [node("EditControl", "Text editor", value="hi")])
    for key, before, after in (("t1", SAVE_AS, saved), ("t2", SAVE_AS, SAVE_AS)):
        d = setc / "captures" / key
        d.mkdir(parents=True)
        (d / "before.json").write_text(json.dumps({"windows": [before]}), encoding="utf-8")
        (d / "after.json").write_text(json.dumps({"windows": [after]}), encoding="utf-8")
    stats = {"set_c_pairs": 0, "set_c_dropped_identical_text": 0, "set_c_tasks_not_recorded_yet": 0}
    examples = bd.build_set_c(setc, stats, names=NAMES)
    assert [(e["id"], e["label"], e["missing_step"]) for e in examples] == [
        ("C/t1/before", "not_done", "Press Save."), ("C/t1/after", "done", None)]
    assert 'value="hi"' in examples[1]["a11y_text"]
    assert stats == {"set_c_pairs": 1, "set_c_dropped_identical_text": 1, "set_c_tasks_not_recorded_yet": 1}


def test_set_c_cancelled_recordings_and_scrubbing(tmp_path):
    setc = tmp_path / "setc"
    tasks = [{"key": key, "app": "Notepad", "category": "save", "task": "Save the note as note.txt.",
              "setup": "s", "final_step": "Press Save.", "cancel_step": "Press Cancel instead."}
             for key in ("t1", "t2")]
    setc.mkdir()
    (setc / "tasks.json").write_text(json.dumps(tasks), encoding="utf-8")
    saved = node("WindowControl", "note.txt - Notepad", [node("TreeItemControl", "Private files")])
    cancelled = node("WindowControl", "*Untitled - Notepad")
    for key, third in (("t1", cancelled), ("t2", saved)):  # t2's "cancelled" screen equals its "after"
        d = setc / "captures" / key
        d.mkdir(parents=True)
        for name, tree in (("before", SAVE_AS), ("after", saved), ("cancelled", third)):
            (d / f"{name}.json").write_text(json.dumps({"windows": [tree]}), encoding="utf-8")
    stats = collections.Counter()
    examples = {e["id"]: e for e in bd.build_set_c(setc, stats, names=NAMES)}
    assert examples["C/t1/cancelled"]["label"] == "not_done"
    assert examples["C/t1/cancelled"]["variant"] == "cancelled"
    assert examples["C/t1/cancelled"]["missing_step"] == "Press Save. (It was cancelled instead.)"
    assert "C/t2/cancelled" not in examples
    assert (stats["set_c_cancelled"], stats["set_c_cancelled_dropped_same_text_as_after"]) == (1, 1)
    assert "Private files" not in examples["C/t1/after"]["a11y_text"]  # personal folder names are scrubbed


def test_candidate_finder_uses_the_last_confirm_and_the_save_dialog(raw_root):
    s = raw.load_session(raw_root / "SU" / "SU1" / "9", raw_root)
    rows = candidates_for(s)
    assert len(rows) == 1
    assert rows[0]["route"] == "event+save_dialog"
    assert rows[0]["before_root"] == "Save As" and rows[0]["after_root"] == "Lyrics - Google Chrome"


def test_is_save_dialog_finds_a_nested_save_prompt():
    nested = node("WindowControl", "", [node("PaneControl", "", [
        node("WindowControl", "Save your changes to this file?")])])
    assert is_save_dialog(nested)
    assert not is_save_dialog(node("WindowControl", "Font"))


def test_identical_screens_of_the_same_task_are_merged_and_counted():
    def ex(i, task, screen, label):
        return {"id": str(i), "task": task, "a11y_text": screen, "label": label}
    rows = [ex(1, "t", 'Window "Save As"', "not_done"), ex(2, "t", 'Window "Save As"', "not_done"),
            ex(3, "other task", 'Window "Save As"', "not_done"),   # same screen, different task: kept
            ex(4, "t", 'Window "x"', "done"), ex(5, "t", 'Window "x"', "not_done")]  # conflicting labels: both kept
    stats = collections.Counter()
    kept = bd.merge_duplicates(rows, "a", stats)
    assert [e["id"] for e in kept] == ["1", "3", "4", "5"]
    assert stats == {"set_a_merged_duplicate_screens": 1, "set_a_identical_screens_with_different_labels": 2}
    history = ("=== snapshot 1 of 2 | desktop window | app a.exe | 1.0 s after start ===\nWindow \"y\"\n\n"
               "=== snapshot 2 of 2 | desktop window | app a.exe | 3.0 s after start ===\nWindow \"x\"")
    assert len(bd.merge_duplicates([ex(6, "t", history, "done"), ex(7, "t", 'Window "x"', "done")], "b",
                                   collections.Counter())) == 1  # compared on the final screen only
