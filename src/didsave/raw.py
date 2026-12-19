"""Read one A11y-CUA session folder into plain Python objects."""
from __future__ import annotations

import bisect
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

TREE_RE = re.compile(r"^(?P<order>\d+)_(?P<app>.+)_(?P<ts>\d{10,})_a11y_tree\.json$")
WEB_TREE_RE = re.compile(r"^web_tab(?P<tab>\d+)_(?P<ts>\d{10,})_a11y_tree\.json$")

# The confirming controls named in the project brief.
CONFIRM_NAMES = {"save", "save as", "ok", "apply", "confirm", "send"}
SAVE_HOTKEYS = {"Ctrl+S", "Ctrl+Shift+S", "F12"}


@dataclass
class Snapshot:
    ts: float            # Unix seconds
    kind: str            # "desktop" or "web"
    app: str             # e.g. "WINWORD.EXE"; "chrome tab" for web trees
    path: Path
    title: str = ""      # root window name, or page title for web trees
    url: str = ""


@dataclass
class Session:
    session_id: str      # e.g. "SU/SU3/9"
    group: str           # BLVU, SU, Claude-Sonnet-4.5, Qwen3-VL-32B-Instruct
    subgroup: str        # participant, or agent condition
    folder: Path
    task: dict
    started_at: float | None
    ended_at: float | None
    events: list[dict] = field(default_factory=list)        # sorted by time
    snapshots: list[Snapshot] = field(default_factory=list)  # sorted by time
    n_trees_outside_window: int = 0

    @property
    def is_agent(self) -> bool:
        return self.group not in ("BLVU", "SU")


def read_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def event_payload(ev: dict) -> dict:
    """``event`` is a dict in most rows and a bare string in others."""
    e = ev.get("event")
    if isinstance(e, dict):
        return e
    return {"type": e} if isinstance(e, str) else {}


def event_window(ev: dict) -> tuple[str | None, str | None]:
    w = ev.get("window")
    if isinstance(w, dict):
        return w.get("application"), w.get("title")
    return ev.get("application"), ev.get("window_title")


def event_focus_name(ev: dict) -> str:
    foc = ev.get("element_under_keyboard_focus") or ev.get("focused_element") or {}
    return str(foc.get("name") or "") if isinstance(foc, dict) else ""


def confirm_name(ev: dict) -> str | None:
    """Name of the confirming control this event activates, or None.

    A confirming action is a save hotkey, a mouse click on an element named in
    CONFIRM_NAMES, or Enter/Space on a focused button named in CONFIRM_NAMES.
    """
    e = event_payload(ev)
    etype = e.get("type")
    if etype == "hotkey" and e.get("combo") in SAVE_HOTKEYS:
        return "save hotkey"
    if etype == "mouse_click":
        under = ev.get("element_under_cursor") or {}
        name = str(under.get("name") or "") if isinstance(under, dict) else ""
    elif etype == "key_press" and e.get("key") in ("Enter", "Space", "Return"):
        foc = ev.get("element_under_keyboard_focus") or ev.get("focused_element") or {}
        if not isinstance(foc, dict) or "Button" not in str(foc.get("control_type") or ""):
            return None
        name = str(foc.get("name") or "")
    else:
        return None
    name = name.strip().lower().rstrip(".").strip()
    return name if name in CONFIRM_NAMES else None


def find_sessions(raw_root: Path) -> list[Path]:
    """Every folder under raw_root that holds a metadata_*.json file."""
    return sorted({p.parent for p in raw_root.rglob("metadata_*.json")})


def load_session(folder: Path, raw_root: Path) -> Session:
    meta_files = sorted(folder.glob("metadata_*.json"))
    if len(meta_files) != 1:
        raise ValueError(f"expected exactly one metadata file in {folder}, found {len(meta_files)}")
    meta = read_json(meta_files[0])
    rel = folder.relative_to(raw_root).parts
    sess = meta.get("session") or {}
    t0, t1 = sess.get("started_at"), sess.get("ended_at")
    t0 = float(t0) if isinstance(t0, (int, float)) else None
    t1 = float(t1) if isinstance(t1, (int, float)) else None

    def inside(ts: float) -> bool:
        return (t0 is None or ts >= t0 - 1) and (t1 is None or ts <= t1 + 1)

    s = Session(
        session_id="/".join(rel), group=rel[0], subgroup=rel[1] if len(rel) > 2 else "",
        folder=folder, task=meta.get("task") or {}, started_at=t0, ended_at=t1,
    )
    for f in sorted(folder.iterdir()):
        if not f.is_file() or f.suffix != ".json" or f.name.startswith("metadata_"):
            continue
        m = TREE_RE.match(f.name)
        if m:
            ts = int(m["ts"]) / 1000.0
            if inside(ts):
                s.snapshots.append(Snapshot(ts=ts, kind="desktop", app=m["app"], path=f))
            else:
                s.n_trees_outside_window += 1
            continue
        log = read_json(f)
        if isinstance(log, list):
            for ev in log:
                if isinstance(ev, dict) and isinstance(ev.get("timestamp"), (int, float)) and inside(ev["timestamp"]):
                    s.events.append(ev)

    tabs = {}
    for app in sess.get("applications") or []:
        for tab in app.get("tabs") or []:
            tabs[(tab.get("order"), tab.get("first_ts"))] = tab
    web_dir = folder / "web_logs"
    if web_dir.is_dir():
        for f in sorted(web_dir.iterdir()):
            m = WEB_TREE_RE.match(f.name)
            if not m:
                continue
            ts = int(m["ts"]) / 1000.0
            if not inside(ts):
                s.n_trees_outside_window += 1
                continue
            tab = tabs.get((int(m["tab"]), int(m["ts"]))) or {}
            s.snapshots.append(Snapshot(ts=ts, kind="web", app="chrome tab", path=f,
                                        title=str(tab.get("title") or ""), url=str(tab.get("url") or "")))
    s.events.sort(key=lambda ev: ev["timestamp"])
    s.snapshots.sort(key=lambda snap: (snap.ts, snap.path.name))
    return s


def events_after(session: Session, ts: float) -> list[dict]:
    times = [ev["timestamp"] for ev in session.events]
    return session.events[bisect.bisect_right(times, ts):]
