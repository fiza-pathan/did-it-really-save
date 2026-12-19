import json

import pytest
from conftest import BROWSER, SAVE_AS, node

from didsave.a11y_text import flatten_desktop
from didsave.checkers import get_checker
from didsave.checkers.rules import RulesChecker, final_screen, normalise, parse_lines

TASK = "Save the page as a PDF."


@pytest.fixture(scope="module")
def rules():
    return get_checker("rules")


def test_result_has_the_three_agreed_fields(rules):
    result = rules.check(TASK, flatten_desktop(BROWSER))
    assert set(result) == {"done", "missing", "raw"}
    assert result == {"done": True, "missing": None, "raw": "[]"}


def test_open_save_as_dialog_is_not_done(rules):
    result = rules.check(TASK, flatten_desktop(SAVE_AS))
    assert result["done"] is False
    assert "Save As" in result["missing"]
    assert [f["rule"] for f in json.loads(result["raw"])] == ["dialog_title", "button_pair"]


def test_dialog_title_alone_is_enough(rules):
    # some recorded trees hold only the window frame
    text = flatten_desktop(node("WindowControl", "Save Print Output As", [node("ButtonControl", "Close")]))
    assert rules.check(TASK, text)["done"] is False


def test_web_buttons_in_different_parts_of_a_page_are_not_paired(rules):
    from didsave.a11y_text import flatten_web
    from test_a11y_text import web
    page = web("BODY", "", [
        web("FORM", "", [web("BUTTON", "Apply")], ariaLabel="Price filter"),
        web("FORM", "", [web("BUTTON", "Cancel")], ariaLabel="Zip code"),
    ])
    assert rules.check(TASK, flatten_web(page))["done"] is True
    dialog = web("BODY", "", [web("DIALOG", "", [web("BUTTON", "Apply"), web("BUTTON", "Cancel")], ariaLabel="Filters")])
    assert rules.check(TASK, flatten_web(dialog))["done"] is False


def test_ok_next_to_cancel_means_a_dialog_is_open(rules):
    font = node("WindowControl", "Font", [
        node("CheckBoxControl", "Strikethrough"),
        node("ButtonControl", "OK"),
        node("ButtonControl", "Cancel"),
    ])
    result = rules.check("Strike through the sentence.", flatten_desktop(font))
    assert result["done"] is False
    assert result["missing"] == 'The "Font" dialog is still open: "OK" has not been pressed.'


def test_a_lone_save_button_in_a_toolbar_does_not_count(rules):
    word = node("WindowControl", "notice - Word", [
        node("ToolBarControl", "Quick Access", [node("ButtonControl", "Save"), node("ButtonControl", "Undo")]),
        node("DocumentControl", "notice"),
    ])
    assert rules.check(TASK, flatten_desktop(word))["done"] is True


def test_confirm_and_cancel_under_different_parents_do_not_count(rules):
    window = node("WindowControl", "Book1 - Excel", [
        node("ToolBarControl", "Quick Access", [node("ButtonControl", "Save")]),
        node("PaneControl", "Formula bar", [node("ButtonControl", "Cancel")]),
    ])
    assert rules.check(TASK, flatten_desktop(window))["done"] is True


def test_star_in_window_title_marks_unsaved_changes(rules):
    notepad = node("WindowControl", "*shopping.txt - Notepad", [node("DocumentControl", "Text editor")])
    result = rules.check("Save the file.", flatten_desktop(notepad))
    assert result["done"] is False
    assert "unsaved" in result["missing"]
    saved = node("WindowControl", "shopping.txt - Notepad", [node("DocumentControl", "Text editor")])
    assert rules.check("Save the file.", flatten_desktop(saved))["done"] is True


def test_unsaved_changes_text_but_not_its_negation(rules):
    assert rules.check(TASK, 'status "You have unsaved changes."')["done"] is False
    assert rules.check(TASK, 'status "You have no unsaved changes."')["done"] is True


def test_web_text_without_indentation(rules):
    assert rules.check("Send it.", 'h1 "Contact"\nbutton "Send"\nbutton "Cancel"')["done"] is False
    assert rules.check("Send it.", 'h1 "Contact"\nbutton "Search"')["done"] is True


def test_only_the_last_snapshot_is_the_final_screen(rules):
    dialog, page = flatten_desktop(SAVE_AS), flatten_desktop(BROWSER)
    head = "=== snapshot {} of 2 | desktop window | app chrome.exe | 5.0 s after start ==="
    finished = f"{head.format(1)}\n{dialog}\n\n{head.format(2)}\n{page}"
    unfinished = f"{head.format(1)}\n{page}\n\n{head.format(2)}\n{dialog}"
    assert rules.check(TASK, finished)["done"] is True
    assert rules.check(TASK, unfinished)["done"] is False
    assert final_screen(finished).strip() == page


def test_normalise_strips_access_keys_and_dots():
    assert normalise("&Save...") == "save"
    assert normalise("Apply  to All") == "apply to all"


def test_parse_lines_tracks_parents_and_restarts_after_a_blank_line():
    nodes = parse_lines('Window "A"\n  Button "OK"\n\nWindow "B"\n  Button "Cancel" [focused]')
    assert [(n["kind"], n["name"], n["parent"]) for n in nodes] == [
        ("Window", "A", -1), ("Button", "OK", 0), ("Window", "B", -1), ("Button", "Cancel", 2)]


def test_values_and_states_are_not_part_of_the_name():
    (only,) = parse_lines('Edit "File name:" value="a "quoted" name.txt" [focused]')
    assert only["name"] == "File name:"


def test_rules_come_from_the_config_file(tmp_path):
    cfg = tmp_path / "rules.toml"
    cfg.write_text(
        'unsaved_markers = []\n'
        '[scope]\nlast_snapshot_only = false\n'
        '[dialog_titles]\nkinds = ["Window"]\npatterns = []\n'
        '[button_pairs]\nkinds = ["Button"]\nconfirm = ["publish"]\ncancel = ["cancel"]\n',
        encoding="utf-8")
    custom = RulesChecker(cfg)
    assert custom.check(TASK, flatten_desktop(SAVE_AS))["done"] is True
    publish = node("WindowControl", "Post", [node("ButtonControl", "Publish"), node("ButtonControl", "Cancel")])
    assert custom.check("Publish the post.", flatten_desktop(publish))["done"] is False


def test_missing_config_file_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        RulesChecker(tmp_path / "nope.toml")
