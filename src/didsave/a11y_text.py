"""Turn accessibility-tree JSON into the plain text a checker reads.

Two input shapes are supported:

* Desktop trees (Windows UI Automation). Nodes have ``name``, ``control_type`` and
  ``children``. A11y-CUA trees have nothing else. Trees recorded by
  ``didsave.capture`` also carry ``value`` and ``states``; those are printed when
  present.
* A11y-CUA "web trees", which are dumps of HTML elements (``tag``, ``role``,
  ``ariaLabel``, ``text``, ``value``, ``children``).
"""
from __future__ import annotations

import re

_WS = re.compile(r"\s+")

# HTML elements that never carry text a screen reader would read
WEB_SKIP_TAGS = {"STYLE", "SCRIPT", "NOSCRIPT", "TEMPLATE", "SVG", "PATH", "G", "DEFS", "LINK", "META", "HEAD"}
# elements a screen reader announces as something the user can act on or land on
WEB_KEEP_TAGS = {
    "A", "BUTTON", "INPUT", "SELECT", "TEXTAREA", "OPTION", "LABEL", "SUMMARY",
    "H1", "H2", "H3", "H4", "H5", "H6", "DIALOG", "FORM", "IMG",
}


def _clean(text) -> str:
    return _WS.sub(" ", str(text or "")).strip()


def flatten_desktop(tree: dict) -> str:
    """One line per node: indentation, control type, quoted name, then value/states."""
    if not isinstance(tree, dict):
        raise TypeError(f"desktop tree must be a dict, got {type(tree).__name__}")
    lines: list[str] = []
    stack = [(tree, 0)]
    while stack:
        node, depth = stack.pop()
        if not isinstance(node, dict):
            continue
        if "error" in node and "control_type" not in node:
            continue  # placeholder left by the recorder when a node could not be read
        ctype = str(node.get("control_type") or "")
        if ctype.endswith("Control"):
            ctype = ctype[: -len("Control")]
        line = f'{"  " * depth}{ctype} "{_clean(node.get("name"))}"'
        if node.get("value") not in (None, ""):
            line += f' value="{_clean(node["value"])}"'
        for state in node.get("states") or []:
            line += f" [{state}]"
        lines.append(line)
        for child in reversed(node.get("children") or []):
            stack.append((child, depth + 1))
    return "\n".join(lines)


def flatten_web(tree: dict, text_limit: int = 120) -> str:
    """Compact text for an A11y-CUA web tree.

    Keeps headings, links, form controls, anything with a role or aria-label, and
    childless elements that have visible text. Each kept element is indented two
    spaces per kept element that contains it (wrappers that are not kept add no
    indentation), so, as in desktop trees, indentation shows which element contains
    which. Consecutive lines with the same text are dropped (the dump repeats a
    parent's text in each of its children).
    """
    if not isinstance(tree, dict):
        raise TypeError(f"web tree must be a dict, got {type(tree).__name__}")
    lines: list[str] = []
    last_content = None
    stack = [(tree, 0)]
    while stack:
        node, depth = stack.pop()
        if not isinstance(node, dict):
            continue
        tag = str(node.get("tag") or "").upper()
        if tag in WEB_SKIP_TAGS:
            continue
        children = node.get("children") or []
        role = node.get("role")
        label = _clean(node.get("ariaLabel"))
        text = _clean(node.get("text"))
        value = node.get("value")
        keep = tag in WEB_KEEP_TAGS or bool(role) or bool(label) or (not children and bool(text))
        shown = label or text
        printed = keep and (shown or value not in (None, ""))
        if printed:
            kind = str(role or tag.lower())
            content = f'{kind} "{shown[:text_limit]}"'
            if value not in (None, ""):
                content += f' value="{_clean(value)[:text_limit]}"'
            if content != last_content:
                lines.append(f'{"  " * depth}{content}')
                last_content = content
        for child in reversed(children):
            stack.append((child, depth + 1 if printed else depth))
    return "\n".join(lines)


def desktop_button_names(tree: dict) -> set[str]:
    """Lower-cased names of every button in a desktop tree."""
    names: set[str] = set()
    stack = [tree]
    while stack:
        node = stack.pop()
        if not isinstance(node, dict):
            continue
        if node.get("control_type") == "ButtonControl":
            names.add(_clean(node.get("name")).lower().rstrip("."))
        stack.extend(node.get("children") or [])
    return names
