import pytest

from didsave.scrub import load_private_names, name_pattern, scrub_name, scrub_setc_text

# a made-up recorder, so no real name is stored in the tests
NAMES = name_pattern(["Jane Doe", "JaneDoe", "JaneDeo", "Doe", "jdoe", "Jane"])
TASK = "Save the note as shopping.txt in the Documents folder."

SAVE_DIALOG = "\n".join([
    'Window "Save As"',
    '  TreeItem "Documents (OneDrive)" value="Documents (OneDrive)" [collapsed]',
    '  TreeItem "Visa Files (OneDrive)" value="Visa Files (OneDrive)" [collapsed]',
    '  TreeItem "End of Quick Access - LOR" value="End of Quick Access - LOR"',
    '  TreeItem "g (OneDrive)" value="g (OneDrive)"',
    '  ListItem "resume_final" value="resume_final"',
    '    Edit "Name" value="resume_final"',
    '    Edit "Type" value="File folder" [read-only]',
    '  ListItem "shopping" value="shopping"',
    '    Edit "Name" value="shopping"',
    '  Edit "Authors" value="Jane Doe" [read-only]',
    '  ToolBar "Address: C:\\Users\\jdoe\\OneDrive\\Documents"',
    '  Button "Up to "Jane - Personal" (Alt + Up Arrow)"',
    '  ListItem "Gym, 7:30"',
    '  Button "Save"',
    '  Button "Back to Thesis_draft (Alt + Left Arrow)"',
    '  Button "Back to Documents (Alt + Left Arrow)"',
])


def test_name_spellings_become_user():
    assert scrub_name("hw1_JaneDoe_HW2 and Doe_JaneDeo by jdoe", NAMES) == "hw1_USER_HW2 and USER_USER by USER"
    assert scrub_name("Janet and Doering are other words", NAMES) == "Janet and Doering are other words"


def test_save_dialog_is_scrubbed_but_task_evidence_stays():
    out = scrub_setc_text(SAVE_DIALOG, TASK, NAMES).split("\n")
    assert out[1] == SAVE_DIALOG.split("\n")[1]  # standard folder kept
    assert out[2] == '  TreeItem "folder (OneDrive)" value="folder (OneDrive)" [collapsed]'
    assert out[3] == '  TreeItem "End of Quick Access - folder" value="End of Quick Access - folder"'
    assert out[4] == '  TreeItem "folder (OneDrive)" value="folder (OneDrive)"'  # "g" is not a task word
    assert out[5:7] == ['  ListItem "file" value="file"', '    Edit "Name" value="file"']
    assert out[8:10] == ['  ListItem "shopping" value="shopping"', '    Edit "Name" value="shopping"']  # named in the task
    assert out[10] == '  Edit "Authors" value="USER" [read-only]'
    assert out[11] == '  ToolBar "Address: C:\\Users\\USER\\OneDrive\\Documents"'
    assert out[12] == '  Button "Up to "folder" (Alt + Up Arrow)"'
    assert out[13:15] == ['  ListItem "Gym, 7:30"', '  Button "Save"']  # lines of other shapes are untouched
    assert out[15] == '  Button "Back to folder (Alt + Left Arrow)"'  # private folder in a navigation button
    assert out[16] == '  Button "Back to Documents (Alt + Left Arrow)"'


def test_sound_event_tree_is_kept_but_folder_trees_after_it_are_scrubbed():
    screen = "\n".join([
        'Window "Sound"',
        '    Tree "Program Events:"',
        '      TreeItem "Windows" [expanded]',
        '        TreeItem "Blocked Pop-up Window"',
        '    CheckBox "Play Windows Startup sound" [checked]',
        '    TreeItem "Thesis_draft"',
    ])
    out = scrub_setc_text(screen, TASK, NAMES).split("\n")
    assert out[:5] == screen.split("\n")[:5]  # event names are not folders
    assert out[5] == '    TreeItem "folder"'  # outside that tree, items are still treated as folders


def test_folder_options_settings_list_is_kept():
    screen = "\n".join([
        'Window "File Explorer Options"',
        '    Tree "Advanced settings:"',
        '      TreeItem "Files and Folders" [expanded]',
        '        TreeItem "Always show icons, never thumbnails" [unchecked]',
    ])
    assert scrub_setc_text(screen, TASK, NAMES) == screen


def test_chrome_memory_usage_is_removed_from_tab_names():
    line = '  TabItem "Book a table - Test page - Memory usage - 17.2 MB" [selected]'
    assert scrub_setc_text(line, TASK, NAMES) == '  TabItem "Book a table - Test page" [selected]'


def test_text_without_personal_details_is_unchanged():
    screen = 'Window "*shopping.txt - Notepad"\n  Document "Text editor" value="eggs milk"'
    assert scrub_setc_text(screen, TASK, NAMES) == screen


def test_the_names_file_must_exist_and_not_be_empty(tmp_path):
    with pytest.raises(FileNotFoundError, match="cannot be built"):
        load_private_names(tmp_path / "missing.txt")
    empty = tmp_path / "names.txt"
    empty.write_text("\n  \n", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        load_private_names(empty)
    empty.write_text("Jane Doe\njdoe\n", encoding="utf-8")
    assert load_private_names(empty) == ["Jane Doe", "jdoe"]
