from conftest import SAVE_AS, node

from didsave.a11y_text import desktop_button_names, flatten_desktop, flatten_web


def test_flatten_desktop_indents_and_shortens_control_types():
    assert flatten_desktop(SAVE_AS) == (
        'Window "Save As"\n'
        '  Edit "File name:"\n'
        '  Button "Save"\n'
        '  Button "Cancel"'
    )


def test_flatten_desktop_skips_error_placeholders():
    tree = node("WindowControl", "W", [{"error": "could not read"}, node("ButtonControl", "OK")])
    assert flatten_desktop(tree) == 'Window "W"\n  Button "OK"'


def test_flatten_desktop_prints_value_and_states_when_present():
    tree = node("WindowControl", "W", [
        node("EditControl", "File name:", value="report.docx", states=["focused"]),
        node("CheckBoxControl", "Read-only", states=["checked", "disabled"]),
    ])
    lines = flatten_desktop(tree).splitlines()
    assert lines[1] == '  Edit "File name:" value="report.docx" [focused]'
    assert lines[2] == '  CheckBox "Read-only" [checked] [disabled]'


def test_flatten_desktop_collapses_whitespace_in_names():
    assert flatten_desktop(node("TextControl", "two\n  lines")) == 'Text "two lines"'


def test_desktop_button_names_are_lowercased():
    assert desktop_button_names(SAVE_AS) == {"save", "cancel"}


def web(tag, text="", children=None, **extra):
    d = {"tag": tag, "id": "", "class": "", "role": None, "ariaLabel": None, "name": None,
         "href": None, "text": text, "children": children or []}
    d.update(extra)
    return d


def test_flatten_web_keeps_controls_and_drops_styles_and_wrappers():
    tree = web("BODY", "Send Hello", [
        web("STYLE", ".a{color:red}"),
        web("DIV", "Send Hello", [
            web("H1", "Hello"),
            web("INPUT", "", value="Alex", ariaLabel="Your name"),
            web("BUTTON", "Send"),
        ]),
    ])
    assert flatten_web(tree) == 'h1 "Hello"\ninput "Your name" value="Alex"\nbutton "Send"'


def test_flatten_web_indents_by_containing_elements():
    # a filter dialog's Apply/Cancel, and an unrelated Cancel in a form elsewhere on the page
    tree = web("BODY", "", [
        web("DIV", "", [web("DIALOG", "", [web("BUTTON", "Apply"), web("BUTTON", "Cancel")], ariaLabel="Filters")]),
        web("FORM", "", [web("BUTTON", "Cancel")], ariaLabel="Zip code"),
    ])
    assert flatten_web(tree) == ('dialog "Filters"\n  button "Apply"\n  button "Cancel"\n'
                                 'form "Zip code"\n  button "Cancel"')


def test_flatten_web_uses_role_and_drops_consecutive_duplicates():
    tree = web("BODY", "", [
        web("DIV", "Saved", role="status"),
        web("DIV", "Saved", role="status"),
    ])
    assert flatten_web(tree) == 'status "Saved"'
