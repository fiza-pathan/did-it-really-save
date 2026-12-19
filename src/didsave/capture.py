"""Record full accessibility trees for Set C (Windows only).

Usage (from the project root):
    .venv\\Scripts\\python.exe -m didsave.capture --list
    .venv\\Scripts\\python.exe -m didsave.capture notepad_save_as
    .venv\\Scripts\\python.exe -m didsave.capture notepad_save_as --phase after
    .venv\\Scripts\\python.exe -m didsave.capture notepad_save_as --phase cancelled

For one task this records two files in data/setc/captures/<task>/:
before.json (everything done except the final confirming step) and after.json
(final step done). Tasks with a "cancel_step" can also get cancelled.json: the same
set-up, but the final step was cancelled instead (labelled not done). Each file holds the accessibility tree of the window in front
and of every other visible window of the same program, with names, control types,
values and states, and no depth limit.

The tool only reads the screen. It never clicks, types or changes anything.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETC_DIR = ROOT / "data" / "setc"
MAX_NODES = 6000
MAX_DEPTH = 40
MAX_VALUE_CHARS = 500
# Windows-shell windows that are never recorded alongside the front window
SHELL_WINDOW_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


def _states(control, auto) -> tuple[list[str], str | None]:
    """Read-only state flags and the value of one control."""
    states: list[str] = []
    value = None
    if not control.IsEnabled:
        states.append("disabled")
    if control.HasKeyboardFocus:
        states.append("focused")
    if control.IsOffscreen:
        states.append("offscreen")
    toggle = control.GetPattern(auto.PatternId.TogglePattern)
    if toggle is not None:
        states.append({0: "unchecked", 1: "checked", 2: "partly checked"}.get(int(toggle.ToggleState), "toggle state unknown"))
    selection = control.GetPattern(auto.PatternId.SelectionItemPattern)
    if selection is not None and selection.IsSelected:
        states.append("selected")
    expand = control.GetPattern(auto.PatternId.ExpandCollapsePattern)
    if expand is not None:
        state = {0: "collapsed", 1: "expanded", 2: "partly expanded"}.get(int(expand.ExpandCollapseState))
        if state:
            states.append(state)
    if control.IsPassword:
        states.append("password field")  # the typed text is deliberately not recorded
    else:
        val = control.GetPattern(auto.PatternId.ValuePattern)
        if val is not None:
            value = str(val.Value or "")[:MAX_VALUE_CHARS]
            if val.IsReadOnly:
                states.append("read-only")
        # Word and similar apps expose page text only through the text pattern
        if not value and control.ControlTypeName in ("DocumentControl", "EditControl"):
            text = control.GetPattern(auto.PatternId.TextPattern)
            if text is not None:
                value = str(text.DocumentRange.GetText(MAX_VALUE_CHARS) or "")
    return states, value


def tree_of(control, auto, budget: list[int], depth: int = 0, skip_handle: int = 0) -> dict | None:
    """Serialise one control and its descendants. ``budget[0]`` counts nodes left.

    ``skip_handle`` is the window handle of a window that is recorded separately
    (the foreground dialog); it is left out here so it is not recorded twice.
    """
    if budget[0] <= 0 or depth > MAX_DEPTH:
        budget[1] = 1  # remember that something was cut off
        return None
    budget[0] -= 1
    states, value = _states(control, auto)
    node = {
        "name": control.Name or "",
        "control_type": control.ControlTypeName or "",
        "automation_id": control.AutomationId or "",
        "states": states,
        "children": [],
    }
    if value not in (None, ""):
        node["value"] = value
    for child in control.GetChildren():
        if skip_handle and child.NativeWindowHandle == skip_handle:
            continue
        sub = tree_of(child, auto, budget, depth + 1, skip_handle)
        if sub is not None:
            node["children"].append(sub)
    return node


def capture_foreground() -> dict:
    """Trees of the foreground window and the other visible windows of its program."""
    if sys.platform != "win32":
        raise RuntimeError("capture works on Windows only")
    import uiautomation as auto

    with auto.UIAutomationInitializerInThread():
        front = auto.GetForegroundControl()
        if front is None:
            raise RuntimeError("no foreground window found")
        top = front.GetTopLevelControl() or front
        pid = top.ProcessId
        windows = [top]
        for other in auto.GetRootControl().GetChildren():
            same = other.NativeWindowHandle == top.NativeWindowHandle
            # minimized windows are skipped: they are not on screen and may hold unrelated private text
            minimized = bool(auto.IsIconic(other.NativeWindowHandle))
            # the desktop and taskbar belong to File Explorer's process; they list the user's
            # desktop files and open apps, which have nothing to do with the task
            shell = other.ClassName in SHELL_WINDOW_CLASSES
            if not same and other.ProcessId == pid and not other.IsOffscreen and not minimized and not shell:
                windows.append(other)
        budget = [MAX_NODES, 0]
        front_handle = top.NativeWindowHandle
        trees = []
        for i, w in enumerate(windows):
            t = tree_of(w, auto, budget, skip_handle=front_handle if i else 0)
            if t is not None:
                trees.append(t)
        return {
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "foreground_title": top.Name or "",
            "n_nodes": MAX_NODES - budget[0],
            "truncated": bool(budget[1]),
            "windows": trees,
        }


def load_tasks(setc_dir: Path = SETC_DIR) -> dict:
    path = setc_dir / "tasks.json"
    if not path.is_file():
        raise FileNotFoundError(f"task sheet not found: {path}")
    with open(path, encoding="utf-8") as f:
        return {t["key"]: t for t in json.load(f)}


def record(task_key: str, phase: str, delay: float, overwrite: bool, setc_dir: Path = SETC_DIR) -> Path:
    out = setc_dir / "captures" / task_key / f"{phase}.json"
    if out.exists() and not overwrite:
        raise FileExistsError(f"{out} already exists; pass --overwrite to replace it")
    for left in range(int(delay), 0, -1):
        print(f"  capturing in {left}... (click into the app now)", flush=True)
        time.sleep(1)
    data = capture_foreground()
    data.update({"task": task_key, "phase": phase})
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    note = "  WARNING: tree was cut off at the node limit" if data["truncated"] else ""
    print(f"  saved {out.relative_to(ROOT)}: window {data['foreground_title']!r}, {data['n_nodes']} nodes{note}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Record before/after accessibility trees for one Set C task.")
    ap.add_argument("task", nargs="?", help="task key from data/setc/tasks.json")
    ap.add_argument("--list", action="store_true", help="list the tasks and which are recorded")
    ap.add_argument("--phase", choices=["before", "after", "cancelled"], help="record only this phase")
    ap.add_argument("--delay", type=float, default=5, help="seconds to switch to the app (default 5)")
    ap.add_argument("--overwrite", action="store_true", help="replace an existing capture")
    args = ap.parse_args()
    tasks = load_tasks()
    if args.list or not args.task:
        for key, t in tasks.items():
            done = [p for p in ("before", "after", "cancelled") if (SETC_DIR / "captures" / key / f"{p}.json").is_file()]
            print(f"{'[x]' if len(done) == 2 else '[ ]'} {key:<34} {t['app']:<14} recorded: {', '.join(done) or 'nothing'}")
        return
    if args.task not in tasks:
        raise SystemExit(f"unknown task {args.task!r}; run with --list to see the task keys")
    t = tasks[args.task]
    print(f"Task: {t['task']}")
    for phase in ([args.phase] if args.phase else ["before", "after"]):
        if phase == "cancelled":
            if not t.get("cancel_step"):
                raise SystemExit(f"task {args.task!r} has no cancel_step in tasks.json")
            print(f"\nCANCELLED. Set up: {t['setup']}\nThen, instead of the final step: {t['cancel_step']}")
        elif phase == "before":
            print(f"\nBEFORE. Set up: {t['setup']}\nStop just before this final step: {t['final_step']}")
        else:
            print(f"\nAFTER. Now do the final step: {t['final_step']}")
        input("Press Enter here when the screen is ready, then click into the app... ")
        record(args.task, phase, args.delay, args.overwrite)


if __name__ == "__main__":
    main()
