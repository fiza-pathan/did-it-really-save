from conftest import click, key

from didsave import raw


def test_confirm_name_for_click_on_save_in_both_event_layouts():
    assert raw.confirm_name(click(1.0, "Save")) == "save"
    assert raw.confirm_name(click(1.0, "Save", as_string=True)) == "save"


def test_confirm_name_ignores_other_buttons():
    assert raw.confirm_name(click(1.0, "Cancel")) is None
    assert raw.confirm_name(click(1.0, "Save and close")) is None


def test_confirm_name_for_enter_on_a_focused_button_only():
    assert raw.confirm_name(key(1.0, "Enter", "OK")) == "ok"
    assert raw.confirm_name(key(1.0, "Enter", "OK", focus_type="EditControl")) is None
    assert raw.confirm_name(key(1.0, "Tab", "OK")) is None


def test_confirm_name_for_save_hotkey():
    ev = {"timestamp": 1.0, "event": {"type": "hotkey", "combo": "Ctrl+S"}, "window": {}}
    assert raw.confirm_name(ev) == "save hotkey"


def test_load_session_reads_labels_and_orders_snapshots(raw_root):
    s = raw.load_session(raw_root / "SU" / "SU1" / "9", raw_root)
    assert (s.session_id, s.group, s.subgroup, s.is_agent) == ("SU/SU1/9", "SU", "SU1", False)
    assert s.task["success"] is True
    assert [round(x.ts) for x in s.snapshots] == [1755700010, 1755700030]
    assert [ev["timestamp"] for ev in s.events] == [1755700005.0, 1755700020.0]


def test_load_session_ignores_trees_outside_the_session_window(raw_root):
    s = raw.load_session(raw_root / "SU" / "SU1" / "11", raw_root)
    assert len(s.snapshots) == 1
    assert s.n_trees_outside_window == 1


def test_find_sessions_finds_every_folder_with_metadata(raw_root):
    assert len(raw.find_sessions(raw_root)) == 7
