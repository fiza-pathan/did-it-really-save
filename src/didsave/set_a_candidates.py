"""List candidate before/after pairs for Set A, with context for manual review.

Usage (from the project root):
    .venv\\Scripts\\python.exe -m didsave.set_a_candidates

Two routes produce candidates, both limited to sessions labelled successful:

* "event": the LAST confirming action in the event log (see ``raw.confirm_name``)
  has a desktop snapshot before it that shows a confirm button and a desktop
  snapshot after it that does not, with different text.
* "save_dialog": the session has a snapshot of a Save dialog and a later desktop
  snapshot. This catches saves confirmed by pressing Enter in the file-name box,
  which the event log does not name as "Save".

Writes data/interim/set_a_candidates.jsonl. The verdicts from manual review live in
data/annotations/set_a_review.csv.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import raw
from .a11y_text import desktop_button_names, flatten_desktop

ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = ROOT / "data" / "raw" / "Reduced-A11y-CUA"
OUT = ROOT / "data" / "interim" / "set_a_candidates.jsonl"

SAVE_DIALOG_TITLE = re.compile(r"^(save( print output)? as|save your changes to this file\?)$", re.I)


def is_save_dialog(tree: dict) -> bool:
    """True if the window, or a window nested up to two levels inside it, is a Save dialog."""
    level = [tree]
    for _ in range(3):
        nxt = []
        for node in level:
            if not isinstance(node, dict):
                continue
            is_window = "Window" in str(node.get("control_type") or "")
            if is_window and SAVE_DIALOG_TITLE.match(str(node.get("name") or "").strip()):
                return True
            nxt.extend(node.get("children") or [])
        level = nxt
    return False


def _titles_after(session: raw.Session, ts: float) -> tuple[int, list[list]]:
    tail = raw.events_after(session, ts)
    titles: list[list] = []
    for ev in tail:
        title = (raw.event_window(ev)[1] or "")[:50]
        if titles and titles[-1][0] == title:
            titles[-1][1] += 1
        else:
            titles.append([title, 1])
    return len(tail), titles[:12]


def _pair_row(session: raw.Session, before: raw.Snapshot, after: raw.Snapshot, b_tree: dict, a_tree: dict) -> dict:
    n_after, titles = _titles_after(session, before.ts)
    return {
        "session": session.session_id,
        "task_id": session.task.get("task_id"),
        "task_title": session.task.get("task_title"),
        "success": session.task.get("success"),
        "before_file": before.path.name,
        "before_root": str(b_tree.get("name") or ""),
        "before_confirm_buttons": sorted(desktop_button_names(b_tree) & raw.CONFIRM_NAMES),
        "after_file": after.path.name,
        "after_root": str(a_tree.get("name") or ""),
        "after_confirm_buttons": sorted(desktop_button_names(a_tree) & raw.CONFIRM_NAMES),
        "text_identical": flatten_desktop(b_tree) == flatten_desktop(a_tree),
        "events_after_before_snapshot": n_after,
        "seconds_before_snapshot_to_end": round(session.ended_at - before.ts, 1) if session.ended_at else None,
        "window_titles_after_before_snapshot": titles,
    }


def find_candidate(session: raw.Session) -> dict | None:
    """Event route. Returns the pair around the last confirming action, or None."""
    confirms = [(ev["timestamp"], name) for ev in session.events if (name := raw.confirm_name(ev))]
    if not confirms:
        return None
    cts, cname = confirms[-1]
    desktop = [s for s in session.snapshots if s.kind == "desktop"]
    before = [s for s in desktop if s.ts <= cts + 0.002]
    after = [s for s in desktop if s.ts > cts + 0.002]
    if not before or not after:
        return None
    b_tree, a_tree = raw.read_json(before[-1].path), raw.read_json(after[0].path)
    if not isinstance(b_tree, dict) or not isinstance(a_tree, dict):
        return None
    return dict(_pair_row(session, before[-1], after[0], b_tree, a_tree), confirm=cname)


def find_save_dialog_candidate(session: raw.Session) -> dict | None:
    """Save-dialog route. Last Save-dialog snapshot and the next desktop snapshot."""
    desktop = [s for s in session.snapshots if s.kind == "desktop"]
    trees = [raw.read_json(s.path) for s in desktop]
    flags = [isinstance(t, dict) and is_save_dialog(t) for t in trees]
    if not any(flags):
        return None
    i = max(k for k, f in enumerate(flags) if f)
    later = [k for k in range(i + 1, len(desktop)) if isinstance(trees[k], dict)]
    if not later:
        return None
    j = later[0]
    return dict(_pair_row(session, desktop[i], desktop[j], trees[i], trees[j]), confirm="save dialog")


def is_reviewable(c: dict) -> bool:
    return bool(c["success"] is True and c["before_confirm_buttons"]
                and not c["after_confirm_buttons"] and not c["text_identical"])


def candidates_for(session: raw.Session) -> list[dict]:
    rows: dict[tuple, dict] = {}
    c = find_candidate(session)
    if c is not None and is_reviewable(c):
        rows[(c["before_file"], c["after_file"])] = dict(c, route="event")
    d = find_save_dialog_candidate(session)
    if d is not None and d["success"] is True:
        key = (d["before_file"], d["after_file"])
        if key in rows:
            rows[key]["route"] = "event+save_dialog"
        else:
            rows[key] = dict(d, route="save_dialog")
    return list(rows.values())


def main() -> None:
    if not RAW_ROOT.is_dir():
        raise SystemExit(f"raw data not found at {RAW_ROOT}; run scripts/download_data.py first")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    counts = {"event": 0, "save_dialog": 0, "event+save_dialog": 0}
    with open(OUT, "w", encoding="utf-8") as f:
        for folder in raw.find_sessions(RAW_ROOT):
            for row in candidates_for(raw.load_session(folder, RAW_ROOT)):
                counts[row["route"]] += 1
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("candidates by route:", counts, "| total:", sum(counts.values()))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
