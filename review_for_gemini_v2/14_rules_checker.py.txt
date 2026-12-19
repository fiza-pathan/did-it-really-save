"""The rules checker: no language model, only patterns from config/rules.toml."""
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from .base import CheckResult

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = ROOT / "config" / "rules.toml"

_LINE = re.compile(r'^(?P<indent> *)(?P<kind>[^\s"]+) "(?P<name>.*?)"(?= value="| \[|$)')
_SNAPSHOT_HEADER = re.compile(r"^=== snapshot \d+ of \d+ \|.*$", re.M)
_WS = re.compile(r"\s+")


def load_rules(path: Path = DEFAULT_CONFIG) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"rules file not found: {path}")
    with open(path, "rb") as f:
        return tomllib.load(f)


def normalise(name: str) -> str:
    """Lower-case a button name and drop access-key marks and trailing dots."""
    name = _WS.sub(" ", name.replace("&", "")).strip().lower()
    return name.rstrip(".…").strip()


def final_screen(text: str) -> str:
    """The part of a multi-snapshot text after the last snapshot header."""
    last = None
    for last in _SNAPSHOT_HEADER.finditer(text):
        pass
    return text if last is None else text[last.end():]


def parse_lines(text: str) -> list[dict]:
    """One dict per recognised line: depth, kind, name, and the index of its parent line."""
    nodes: list[dict] = []
    stack: list[int] = []  # indexes into nodes, one per open ancestor
    for line in text.splitlines():
        m = _LINE.match(line)
        if m is None:
            if not line.strip():
                stack.clear()  # a blank line separates windows
            continue
        depth = len(m["indent"]) // 2
        while stack and nodes[stack[-1]]["depth"] >= depth:
            stack.pop()
        nodes.append({"depth": depth, "kind": m["kind"], "name": m["name"],
                      "parent": stack[-1] if stack else -1})
        stack.append(len(nodes) - 1)
    return nodes


def _window_name(nodes: list[dict], index: int) -> str:
    """Name of the nearest enclosing window, or of the parent if there is none."""
    i = index
    while i != -1:
        if nodes[i]["kind"] in ("Window", "Dialog", "dialog") and nodes[i]["name"]:
            return nodes[i]["name"]
        i = nodes[i]["parent"]
    return ""


class RulesChecker:
    name = "rules"

    def __init__(self, config_path: Path = DEFAULT_CONFIG):
        cfg = load_rules(config_path)
        self.last_snapshot_only = bool(cfg["scope"]["last_snapshot_only"])
        titles = cfg["dialog_titles"]
        self.title_kinds = set(titles["kinds"])
        self.title_patterns = [re.compile(p, re.I) for p in titles["patterns"]]
        pairs = cfg["button_pairs"]
        self.button_kinds = set(pairs["kinds"])
        self.confirm = {normalise(n) for n in pairs["confirm"]}
        self.cancel = {normalise(n) for n in pairs["cancel"]}
        self.markers = [
            {"kinds": set(m["kinds"]) if "kinds" in m else None,
             "pattern": re.compile(m["pattern"], re.I), "message": m["message"]}
            for m in cfg["unsaved_markers"]
        ]

    def findings(self, a11y_text: str) -> list[dict]:
        """Every rule that matched, in the order: dialog titles, button pairs, unsaved markers."""
        text = final_screen(a11y_text) if self.last_snapshot_only else a11y_text
        nodes = parse_lines(text)
        found: list[dict] = []

        for node in nodes:
            if node["kind"] in self.title_kinds and any(p.search(node["name"]) for p in self.title_patterns):
                found.append({"rule": "dialog_title", "name": node["name"],
                              "message": f'The "{node["name"]}" dialog is still open and has not been confirmed.'})

        by_parent: dict[int, dict] = {}
        for i, node in enumerate(nodes):
            if node["kind"] not in self.button_kinds:
                continue
            name = normalise(node["name"])
            slot = by_parent.setdefault(node["parent"], {"confirm": None, "cancel": None, "first": i})
            if name in self.confirm and slot["confirm"] is None:
                slot["confirm"] = node["name"]
            if name in self.cancel and slot["cancel"] is None:
                slot["cancel"] = node["name"]
        for slot in by_parent.values():
            if slot["confirm"] is not None and slot["cancel"] is not None:
                window = _window_name(nodes, slot["first"])
                where = f'The "{window}" dialog' if window else "A dialog"
                found.append({"rule": "button_pair", "name": window, "confirm": slot["confirm"],
                              "message": f'{where} is still open: "{slot["confirm"]}" has not been pressed.'})

        for node in nodes:
            for marker in self.markers:
                if marker["kinds"] is not None and node["kind"] not in marker["kinds"]:
                    continue
                if marker["pattern"].search(node["name"]):
                    found.append({"rule": "unsaved_marker", "name": node["name"], "message": marker["message"]})
        return found

    def check(self, task: str, a11y_text: str) -> CheckResult:
        found = self.findings(a11y_text)
        return {"done": not found, "missing": found[0]["message"] if found else None,
                "raw": json.dumps(found, ensure_ascii=False)}
