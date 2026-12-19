"""Remove the recorder's personal details from Set C screen text.

Set C was recorded on a personal laptop. Save and Open dialogs show File Explorer's
folder tree and the contents of the current folder, so the raw recordings list the
owner's private folders and files, and Office shows the owner's name. None of that is
needed for any task. This module rewrites the screen text so that:

* every spelling of the owner's name becomes "USER";
* folder names (in the folder tree and in Back / Forward / Up buttons) keep standard
  Windows folder names and any name the task itself mentions; every other folder
  becomes "folder". Items of trees known to hold no folders (SAFE_TREES, e.g. the
  Sound dialog's list of program events) are kept; every other tree is treated as a
  folder tree, so an unknown tree is hidden rather than leaked;
* file-list rows keep names the task mentions (for example the file the task saves,
  which is evidence that the save worked); every other file becomes "file";
* Chrome's tab names lose their " - Memory usage - 17.2 MB" part: it changes between
  screens of one task for no reason related to the task, so a checker could guess from it.

The owner's name spellings are read from config/private_names.txt (one per line), a
local file that is never committed, so the name never appears in the code.

Only these line shapes are changed; all other lines are left exactly as recorded.
The raw recordings in data/setc/captures are not modified.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE_NAMES = ROOT / "config" / "private_names.txt"

STANDARD_FOLDERS = {
    "home", "gallery", "desktop", "documents", "downloads", "music", "pictures", "videos", "this pc",
    "network", "onedrive", "quick access", "windows (c:)", "local disk (c:)", "new volume (d:)",
    "3d objects", "contacts", "favorites", "links", "saved games", "searches", "camera roll",
    "saved pictures", "screenshots", "public", "users", "program files", "program files (x86)",
    "programdata", "windows", "recent", "attachments",
}
# trees whose items are not folders: Sound dialog > Sounds tab > "Program Events:",
# File Explorer Options > View tab > "Advanced settings:"
SAFE_TREES = {"Program Events:", "Advanced settings:"}
_TREE_ROOT = re.compile(r'^(?P<indent>\s*)Tree "(?P<name>[^"]*)"')
_TREE = re.compile(r'^(?P<indent>\s*)TreeItem "(?P<name>[^"]*)"(?P<rest>.*)$')
_ROW = re.compile(r'^(?P<indent>\s*)ListItem "(?P<name>[^"]*)"(?P<rest>.*)$')
_NAME_CELL = re.compile(r'^(?P<indent>\s*)Edit "Name" value="(?P<name>[^"]*)"(?P<rest>.*)$')
# File Explorer's navigation buttons, e.g. Button "Back to MyFolder (Alt + Left Arrow)"
# or Button "Up to "Documents" (Alt + Up Arrow)"
_NAV = re.compile(r'(?P<verb>Back to|Forward to|Up to) (?P<q>"?)(?P<name>[^"(]+?)(?P=q) (?P<key>\(Alt \+ [^)]*\))')
_MEMORY = re.compile(r" - Memory usage - [\d.,]+ [KMG]B")
_PREFIX = re.compile(r"^(Start of Quick Access - |End of Quick Access - )")
_SUFFIX = re.compile(r"( \(OneDrive\)| \(pinned\))+$")


def load_private_names(path: Path = PRIVATE_NAMES) -> list[str]:
    """The owner's name spellings, one per line. Raises if the file is missing or empty."""
    if not path.is_file():
        raise FileNotFoundError(
            f"{path} not found. Set C cannot be built without it: write each spelling of the "
            "recorder's name on its own line (for example first name, last name, user name).")
    names = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not names:
        raise ValueError(f"{path} is empty")
    return names


def name_pattern(names: list[str]) -> re.Pattern:
    """One pattern matching any spelling, longest first, not inside a longer word."""
    parts = [re.escape(n).replace(r"\ ", r"\s*") for n in sorted(set(names), key=len, reverse=True)]
    return re.compile(rf"(?<![A-Za-z])(?:{'|'.join(parts)})(?![A-Za-z])", re.IGNORECASE)


def scrub_name(text: str, names: re.Pattern) -> str:
    return names.sub("USER", text)


def _mentioned(name: str, task: str) -> bool:
    """True if the task text names this file or folder (whole words, at least 3 characters)."""
    name = name.strip().lower()
    stem = name.rsplit(".", 1)[0] if "." in name else name
    return any(len(w) >= 3 and re.search(rf"(?<!\w){re.escape(w)}(?!\w)", task) for w in {name, stem})


def _folder(label: str, task: str) -> str:
    prefix = _PREFIX.match(label)
    head = prefix.group(0) if prefix else ""
    body = label[len(head):]
    suffix = _SUFFIX.search(body)
    tail = suffix.group(0) if suffix else ""
    base = body[: len(body) - len(tail)]
    if base.lower() in STANDARD_FOLDERS or _mentioned(base, task):
        return label
    return f"{head}folder{tail}"


def _relabel(match: re.Match, kind: str, new: str) -> str:
    """Rebuild a matched line with a new name, also in its value="..." if that repeats the name."""
    rest = match["rest"].replace(f'value="{match["name"]}"', f'value="{new}"', 1)
    return f'{match["indent"]}{kind} "{new}"{rest}'


def scrub_setc_text(text: str, task: str, names: re.Pattern) -> str:
    """Screen text of one Set C example with the owner's details removed (see module doc)."""
    task = task.lower()
    lines = [scrub_name(line, names) for line in text.split("\n")]
    out: list[str] = []
    hide_next_name_cell = False
    safe_tree_indent: int | None = None  # set while inside a tree from SAFE_TREES
    for i, line in enumerate(lines):
        indent = len(line) - len(line.lstrip())
        if safe_tree_indent is not None and indent <= safe_tree_indent:
            safe_tree_indent = None
        root = _TREE_ROOT.match(line)
        if root and root["name"] in SAFE_TREES:
            safe_tree_indent = indent
        tree = _TREE.match(line) if safe_tree_indent is None else None
        row = _ROW.match(line)
        cell = _NAME_CELL.match(line)
        if tree:
            line = _relabel(tree, "TreeItem", _folder(tree["name"], task))
        elif row and i + 1 < len(lines) and _NAME_CELL.match(lines[i + 1]):
            # one row of a folder's file list: the row line is followed by its "Name" cell
            hide_next_name_cell = not _mentioned(row["name"], task)
            if hide_next_name_cell:
                line = _relabel(row, "ListItem", "file")
        elif cell and hide_next_name_cell:
            line = f'{cell["indent"]}Edit "Name" value="file"{cell["rest"]}'
            hide_next_name_cell = False
        line = _NAV.sub(lambda m: f'{m["verb"]} {m["q"]}{_folder(m["name"], task)}{m["q"]} {m["key"]}', line)
        line = _MEMORY.sub("", line)
        out.append(line)
    return "\n".join(out)
