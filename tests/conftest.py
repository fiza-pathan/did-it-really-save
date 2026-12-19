"""Small hand-written fixtures: a tiny fake A11y-CUA download."""
import json
from pathlib import Path

import pytest


def node(control_type, name="", children=None, **extra):
    d = {"name": name, "control_type": control_type, "automation_id": "",
         "bounding_rectangle": {"left": 0, "top": 0, "right": 1, "bottom": 1},
         "children": children or []}
    d.update(extra)
    return d


SAVE_AS = node("WindowControl", "Save As", [
    node("EditControl", "File name:"),
    node("ButtonControl", "Save"),
    node("ButtonControl", "Cancel"),
])
BROWSER = node("WindowControl", "Lyrics - Google Chrome", [
    node("DocumentControl", "Lyrics"),
    node("ButtonControl", "Close"),
])
WORD = node("WindowControl", "Document1 - Word", [node("DocumentControl", "Document1")])


def click(ts, name, title="Save As", app="chrome.exe", as_string=False):
    return {"timestamp": ts,
            "event": "mouse_click" if as_string else {"type": "mouse_click"},
            "window": {"application": app, "title": title},
            "element_under_keyboard_focus": {"name": "", "control_type": "PaneControl"},
            "element_under_cursor": {"name": name, "control_type": "ButtonControl"},
            "cursor_position": [1, 1]}


def key(ts, key_name, focus_name, focus_type="ButtonControl", title="Save As", app="chrome.exe"):
    return {"timestamp": ts, "event": {"type": "key_press", "key": key_name},
            "window": {"application": app, "title": title},
            "element_under_keyboard_focus": {"name": focus_name, "control_type": focus_type},
            "element_under_cursor": {"name": "", "control_type": "PaneControl"},
            "cursor_position": [1, 1]}


def make_session(root: Path, rel: str, task_id: int, success: bool, trees: dict, events: list,
                 group="Web", start=1755700000.0, end=1755700100.0, **task_extra):
    """trees maps "<order>_<app>_<timestamp_ms>" to a tree dict."""
    folder = root / rel
    folder.mkdir(parents=True)
    task = {"task_id": task_id, "task_title": f"Task {task_id}", "instruction": f"Do task {task_id}.",
            "context": "Because.", "task_group": group, "success": success}
    task.update(task_extra)
    meta = {"task": task, "session": {"started_at": start, "ended_at": end, "applications": []},
            "accessibility": {}}
    (folder / f"metadata_{task_id}.json").write_text(json.dumps(meta), encoding="utf-8")
    (folder / "1_chrome.exe.json").write_text(json.dumps(events), encoding="utf-8")
    for stem, tree in trees.items():
        (folder / f"{stem}_a11y_tree.json").write_text(json.dumps(tree), encoding="utf-8")
    return folder


@pytest.fixture
def raw_root(tmp_path):
    root = tmp_path / "raw"
    # task 9: a clean Save As pair, a pair with identical text, and an agent failure
    make_session(root, "SU/SU1/9", 9, True,
                 {"1_chrome.exe_1755700010000": SAVE_AS, "1_chrome.exe_1755700030000": BROWSER},
                 [click(1755700005.0, "Print", title="Lyrics"), click(1755700020.0, "Save")])
    make_session(root, "SU/SU2/9", 9, True,
                 {"1_chrome.exe_1755700010000": SAVE_AS, "1_chrome.exe_1755700030000": SAVE_AS},
                 [click(1755700020.0, "Save")])
    make_session(root, "Claude-Sonnet-4.5/Default/9", 9, False,
                 {"1_chrome.exe_1755700010000": SAVE_AS}, [click(1755700005.0, "Print", title="Lyrics")])
    # task 10: a human failure with a note, and an agent run with no data at all
    make_session(root, "BLVU/BLVU1/10", 10, False, {"1_chrome.exe_1755700010000": BROWSER},
                 [key(1755700005.0, "Tab", "Lyrics", "DocumentControl")],
                 failure_reason="Ran out of time", failure_notes="could not find the menu")
    make_session(root, "Qwen3-VL-32B-Instruct/Magnifier/10", 10, False, {}, [])
    # tasks 11 and 12 give the split something to choose from; one tree is a leftover
    # from another recording attempt (timestamp far outside the session)
    make_session(root, "SU/SU1/11", 11, True,
                 {"1_WINWORD.EXE_1755700010000": WORD, "1_WINWORD.EXE_1755799999000": WORD}, [], group="Docs")
    make_session(root, "SU/SU1/12", 12, True, {"1_WINWORD.EXE_1755700010000": WORD}, [], group="Docs")
    return root


@pytest.fixture
def review_csv(tmp_path):
    path = tmp_path / "review.csv"
    path.write_text(
        "session,before_file,after_file,verdict,confidence,reason\n"
        "SU/SU1/9,1_chrome.exe_1755700010000_a11y_tree.json,1_chrome.exe_1755700030000_a11y_tree.json,keep,high,ok\n"
        "SU/SU2/9,1_chrome.exe_1755700010000_a11y_tree.json,1_chrome.exe_1755700030000_a11y_tree.json,keep,high,ok\n"
        "Claude-Sonnet-4.5/Default/9,1_chrome.exe_1755700010000_a11y_tree.json,1_chrome.exe_1755700010000_a11y_tree.json,drop,,no\n",
        encoding="utf-8")
    return path
