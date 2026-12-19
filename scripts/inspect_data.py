"""Phase 0: measure what is actually in the Reduced A11y-CUA download.

Usage (from the project root):
    .venv\\Scripts\\python.exe -I scripts\\inspect_data.py [--skip-web]

Reads data/raw/Reduced-A11y-CUA/ and writes docs/data_report_numbers.json.
Every number in docs/data_report.md comes from that JSON file.
Standard library only.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "Reduced-A11y-CUA"
OUT = ROOT / "docs" / "data_report_numbers.json"

# Button names from the project brief, plus a wider list reported separately.
CONFIRM_STRICT = {"save", "save as", "ok", "apply", "confirm", "send"}
CONFIRM_WIDE = CONFIRM_STRICT | {
    "submit", "done", "yes", "insert", "open", "create", "add", "replace",
    "export", "print", "finish", "next", "close", "select", "choose", "set",
}
SAVE_HOTKEYS = {"Ctrl+S", "Ctrl+Shift+S", "F12"}
TREE_RE = re.compile(r"^(?P<order>\d+)_(?P<app>.+)_(?P<ts>\d{10,})_a11y_tree\.json$")


def norm(name) -> str:
    return (name or "").strip().lower().rstrip(".").strip()


def load_json(path: Path, errors: list):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # recorded and reported, never hidden
        errors.append({"file": str(path.relative_to(RAW)), "error": f"{type(e).__name__}: {e}"})
        return None


def walk_desktop(tree):
    """Return (lines, n_nodes, max_depth, node_keys, n_error_nodes, button_names)."""
    lines, keys, buttons = [], collections.Counter(), set()
    n = max_depth = n_err = 0
    stack = [(tree, 0)]
    while stack:
        node, d = stack.pop()
        if not isinstance(node, dict):
            continue
        n += 1
        max_depth = max(max_depth, d)
        keys.update(node.keys())
        if "error" in node:
            n_err += 1
        ct = node.get("control_type") or ""
        nm = node.get("name") or ""
        lines.append(f"{'  ' * d}{ct} \"{nm}\"")
        if ct == "ButtonControl":
            buttons.add(norm(nm))
        for ch in reversed(node.get("children") or []):
            stack.append((ch, d + 1))
    return lines, n, max_depth, keys, n_err, buttons


def walk_web(tree):
    keys = collections.Counter()
    n = max_depth = text_chars = 0
    stack = [(tree, 0)]
    while stack:
        node, d = stack.pop()
        if not isinstance(node, dict):
            continue
        n += 1
        max_depth = max(max_depth, d)
        keys.update(node.keys())
        text_chars += len(node.get("text") or "")
        for ch in node.get("children") or []:
            stack.append((ch, d + 1))
    return n, max_depth, keys, text_chars


def describe(values):
    values = sorted(values)
    if not values:
        return {"n": 0}
    q = lambda p: values[min(len(values) - 1, int(p * len(values)))]
    return {
        "n": len(values), "min": values[0], "p10": q(0.10), "p25": q(0.25),
        "median": statistics.median(values), "mean": round(statistics.fmean(values), 2),
        "p75": q(0.75), "p90": q(0.90), "max": values[-1],
    }


def group_of(rel_parts):
    """('BLVU','BLVU1','25') -> ('BLVU','BLVU1'); agents -> (agent, condition)."""
    return rel_parts[0], rel_parts[1] if len(rel_parts) > 2 else ""


def ev_payload(ev) -> dict:
    """The "event" field is a dict {"type": ...} in most rows but a bare string
    (e.g. "mouse_click") in others. Return a dict either way."""
    e = ev.get("event")
    if isinstance(e, dict):
        return e
    return {"type": e} if isinstance(e, str) else {}


def ev_window(ev):
    """(application, title) for both the nested layout and the rare flat layout."""
    w = ev.get("window")
    if isinstance(w, dict):
        return w.get("application"), w.get("title")
    return ev.get("application"), ev.get("window_title")


def confirm_kind(ev):
    """Classify a desktop event as a confirming action, or return None."""
    e = ev_payload(ev)
    t = e.get("type")
    if t == "hotkey" and e.get("combo") in SAVE_HOTKEYS:
        return "save_hotkey", "strict"
    if t == "mouse_click":
        nm = norm((ev.get("element_under_cursor") or {}).get("name"))
    elif t == "key_press" and e.get("key") in ("Enter", "Space", "Return"):
        foc = ev.get("element_under_keyboard_focus") or ev.get("focused_element") or {}
        if "Button" not in (foc.get("control_type") or ""):
            return None
        nm = norm(foc.get("name"))
    else:
        return None
    if nm in CONFIRM_STRICT:
        return nm, "strict"
    if nm in CONFIRM_WIDE:
        return nm, "wide"
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-web", action="store_true", help="do not parse the large web trees")
    args = ap.parse_args()
    if not RAW.is_dir():
        raise SystemExit(f"raw data not found at {RAW}; run scripts/download_data.py first")

    errors: list = []
    meta_files = sorted(RAW.rglob("metadata_*.json"))
    C = collections.Counter
    sess_by_group, sess_by_sub = C(), C()
    task_keys, session_keys, app_keys, top_keys = C(), C(), C(), C()
    success_by_group, success_by_sub = collections.defaultdict(C), collections.defaultdict(C)
    failure_fields = collections.defaultdict(C)
    task_titles = collections.defaultdict(set)
    task_instr = collections.defaultdict(set)
    task_group_names = C()
    desktop_node_keys, web_node_keys = C(), C()
    dt_per_session, wt_per_session, dt_on_disk_total = [], [], []
    dt_by_group, wt_by_group = C(), C()
    nodes_per_tree, depth_per_tree, chars_per_tree = [], [], []
    web_nodes, web_depths, web_chars = [], [], []
    gaps_all, gaps_same_root = [], []
    tail_gap, events_after_last = [], []
    focus_check = C()
    pair = collections.defaultdict(C)       # keyed by group, plus "ALL"
    pair_tasks = collections.defaultdict(set)
    confirm_names = C()
    event_shapes, event_types = C(), C()
    mismatch = C()
    duration = []
    root_names_of_last = C()
    examples = []
    per_session_rows = []

    for mf in meta_files:
        sdir = mf.parent
        rel = sdir.relative_to(RAW).parts
        grp, sub = group_of(rel)
        sid = "/".join(rel)
        meta = load_json(mf, errors)
        if meta is None:
            continue
        sess_by_group[grp] += 1
        sess_by_sub[f"{grp}/{sub}"] += 1
        top_keys.update(meta.keys())
        task = meta.get("task") or {}
        sess = meta.get("session") or {}
        task_keys.update(task.keys())
        session_keys.update(sess.keys())
        tid = task.get("task_id")
        task_titles[tid].add(task.get("task_title"))
        task_instr[tid].add(task.get("instruction"))
        task_group_names[task.get("task_group")] += 1
        succ = task.get("success")
        success_by_group[grp][repr(succ)] += 1
        success_by_sub[f"{grp}/{sub}"][repr(succ)] += 1
        for k, v in task.items():
            if "fail" in k.lower() or "reason" in k.lower():
                failure_fields[k][f"{grp}: {v!r}"[:160]] += 1
        t0, t1 = sess.get("started_at"), sess.get("ended_at")
        if isinstance(t0, (int, float)) and isinstance(t1, (int, float)):
            duration.append(round(t1 - t0, 1))

        # ---- event logs (every non-metadata, non-tree json in the session folder)
        events = []
        listed_trees = set()
        for a in sess.get("applications") or []:
            app_keys.update(a.keys())
            listed_trees.update(a.get("a11y_tree_files") or [])
        tree_files = []
        for f in sorted(sdir.iterdir()):
            if not f.is_file() or f.suffix != ".json" or f.name.startswith("metadata_"):
                continue
            m = TREE_RE.match(f.name)
            if m:
                tree_files.append((int(m["ts"]) / 1000.0, m["app"], f))
                continue
            log = load_json(f, errors)
            if isinstance(log, list):
                for ev in log:
                    if isinstance(ev, dict) and isinstance(ev.get("timestamp"), (int, float)):
                        events.append(ev)
                        shape = "dict" if isinstance(ev.get("event"), dict) else "bare string"
                        layout = "nested window" if isinstance(ev.get("window"), dict) else "flat (old layout)"
                        event_shapes[f"event is {shape}, {layout}"] += 1
                        event_types[ev_payload(ev).get("type")] += 1
                    else:
                        event_shapes["row without numeric timestamp"] += 1
            elif log is not None:
                event_shapes["log file that is not a list"] += 1
        events.sort(key=lambda ev: ev["timestamp"])
        ev_ts = [ev["timestamp"] for ev in events]
        tree_files.sort(key=lambda x: x[0])
        on_disk = {f.name for _, _, f in tree_files}
        if on_disk != listed_trees:
            mismatch["sessions_where_disk_trees_differ_from_metadata_list"] += 1
            mismatch["trees_on_disk_not_listed"] += len(on_disk - listed_trees)
            mismatch["trees_listed_not_on_disk"] += len(listed_trees - on_disk)
        # Some folders hold leftovers from another recording attempt (timestamps days
        # away from started_at..ended_at). Count them, then leave them out of the
        # timing and pair analysis below. They are still counted in the totals.
        n_trees_on_disk = len(tree_files)
        if isinstance(t0, (int, float)) and isinstance(t1, (int, float)):
            inside = lambda ts: t0 - 1 <= ts <= t1 + 1
            outside = sum(1 for ts, _, _ in tree_files if not inside(ts))
            if outside:
                mismatch["sessions_with_tree_timestamps_outside_session_window"] += 1
                mismatch["trees_outside_session_window"] += outside
            ev_out = sum(1 for ev in events if not inside(ev["timestamp"]))
            if ev_out:
                mismatch["sessions_with_event_timestamps_outside_session_window"] += 1
                mismatch["events_outside_session_window"] += ev_out
            tree_files = [x for x in tree_files if inside(x[0])]
            events = [ev for ev in events if inside(ev["timestamp"])]
            ev_ts = [ev["timestamp"] for ev in events]
        else:
            mismatch["sessions_without_numeric_start_end"] += 1

        # ---- desktop trees
        snaps = []
        for ts, app, f in tree_files:
            tree = load_json(f, errors)
            if tree is None:
                continue
            lines, n, md, keys, n_err, buttons = walk_desktop(tree)
            desktop_node_keys.update(keys)
            text = "\n".join(lines)
            nodes_per_tree.append(n)
            depth_per_tree.append(md)
            chars_per_tree.append(len(text))
            root = tree.get("name") if isinstance(tree, dict) else None
            snaps.append({
                "ts": ts, "app": app, "root": root or "", "text": text, "file": f.name,
                "strict": bool(buttons & CONFIRM_STRICT), "wide": bool(buttons & CONFIRM_WIDE),
                "err": n_err,
            })
            # did this snapshot coincide with a change of window?
            i = bisect.bisect_left(ev_ts, ts - 0.002)
            if i < len(events) and abs(ev_ts[i] - ts) <= 0.002:
                if i == 0:
                    focus_check["first_event_of_session"] += 1
                else:
                    same = ev_window(events[i]) == ev_window(events[i - 1])
                    focus_check["prev_event_same_app_and_title" if same else "prev_event_other_app_or_title"] += 1
            else:
                focus_check["no_event_with_matching_timestamp"] += 1

        n_dt = len(snaps)
        dt_on_disk_total.append(n_trees_on_disk)
        dt_per_session.append(n_dt)
        dt_by_group[grp] += n_trees_on_disk
        for a, b in zip(snaps, snaps[1:]):
            g = round(b["ts"] - a["ts"], 3)
            gaps_all.append(g)
        last_seen = {}
        for s in snaps:
            key = (s["app"], s["root"])
            if key in last_seen:
                gaps_same_root.append(round(s["ts"] - last_seen[key], 3))
            last_seen[key] = s["ts"]
        if snaps and isinstance(t1, (int, float)):
            tail_gap.append(round(t1 - snaps[-1]["ts"], 1))
            events_after_last.append(len(events) - bisect.bisect_right(ev_ts, snaps[-1]["ts"] + 0.002))
            root_names_of_last[snaps[-1]["root"][:60]] += 1
            last_snapshot_info = {"seconds_before_end": tail_gap[-1], "events_after": events_after_last[-1],
                                  "root": snaps[-1]["root"][:80]}
        else:
            last_snapshot_info = None

        # ---- web trees
        wdir = sdir / "web_logs"
        wtrees = sorted(wdir.glob("*_a11y_tree.json")) if wdir.is_dir() else []
        wt_per_session.append(len(wtrees))
        wt_by_group[grp] += len(wtrees)
        if not args.skip_web:
            for wf in wtrees:
                wt = load_json(wf, errors)
                if wt is None:
                    continue
                n, md, keys, tc = walk_web(wt)
                web_node_keys.update(keys)
                web_nodes.append(n)
                web_depths.append(md)
                web_chars.append(tc)

        # ---- before/after pair analysis (desktop only)
        row = {"session": sid, "group": grp, "sub": sub, "task_id": tid, "success": succ,
               "n_desktop_trees": n_dt, "n_web_trees": len(wtrees), "n_events": len(events),
               "task_title": task.get("task_title"), "last_snapshot": last_snapshot_info}
        flags = C()
        flags["sessions"] = 1
        if n_dt >= 1:
            flags["has_1plus_desktop_tree"] = 1
        if n_dt >= 2:
            flags["has_2plus_desktop_trees"] = 1
            if snaps[-1]["text"] != snaps[-2]["text"]:
                flags["last_two_trees_differ"] = 1
        # (A) dialog-snapshot route: a snapshot showing a confirm button, then a later
        #     snapshot without one whose text differs
        for level in ("strict", "wide"):
            idx = [i for i, s in enumerate(snaps) if s[level]]
            if idx:
                flags[f"A_{level}_has_confirm_button_snapshot"] = 1
                if snaps[-1][level]:
                    flags[f"A_{level}_LAST_snapshot_still_shows_confirm_button"] = 1
                last_i = idx[-1]
                later = [s for s in snaps[last_i + 1:] if not s[level] and s["text"] != snaps[last_i]["text"]]
                if later:
                    flags[f"A_{level}_confirm_snapshot_then_later_different_snapshot"] = 1
                    if level == "strict" and len(examples) < 12:
                        examples.append({"session": sid, "task_id": tid, "success": succ,
                                         "before": snaps[last_i]["file"], "before_root": snaps[last_i]["root"],
                                         "after": later[0]["file"], "after_root": later[0]["root"]})
        # (B) event-log route: last confirming action, nearest snapshot before and after
        for level in ("strict", "wide"):
            conf = []
            for ev in events:
                ck = confirm_kind(ev)
                if ck and (level == "wide" or ck[1] == "strict"):
                    conf.append((ev["timestamp"], ck[0]))
            if not conf:
                continue
            flags[f"B_{level}_has_confirm_event"] = 1
            cts, cname = conf[-1]
            if level == "wide":
                confirm_names[cname] += 1
            before = [s for s in snaps if s["ts"] <= cts + 0.002]
            after = [s for s in snaps if s["ts"] > cts + 0.002]
            if before:
                flags[f"B_{level}_snapshot_before"] = 1
            if after:
                flags[f"B_{level}_snapshot_after"] = 1
            if before and after:
                flags[f"B_{level}_both"] = 1
                if level == "strict":
                    row["B_strict_pair"] = {
                        "confirm": cname, "confirm_ts": cts,
                        "before": before[-1]["file"], "before_root": before[-1]["root"][:80],
                        "after": after[0]["file"], "after_root": after[0]["root"][:80],
                        "before_shows_confirm_button": before[-1]["strict"],
                        "after_shows_confirm_button": after[0]["strict"],
                        "seconds_confirm_to_after": round(after[0]["ts"] - cts, 2),
                        "events_after_confirm": len(events) - bisect.bisect_right(ev_ts, cts),
                        "text_differs": before[-1]["text"] != after[0]["text"],
                    }
                if before[-1]["text"] != after[0]["text"]:
                    flags[f"B_{level}_both_and_text_differs"] = 1
                    if before[-1][level] and not after[0][level]:
                        flags[f"B_{level}_both_differs_and_confirm_button_gone"] = 1
        for k, v in flags.items():
            pair["ALL"][k] += v
            pair[grp][k] += v
            pair[f"success={succ!r}"][k] += v
            if k != "sessions":
                pair_tasks[k].add(tid)
        row.update({k: 1 for k in flags if k != "sessions"})
        per_session_rows.append(row)

    multi_title = {str(k): sorted(map(str, v)) for k, v in task_titles.items() if len(v) > 1}
    multi_instr = {str(k): len(v) for k, v in task_instr.items() if len(v) > 1}
    out = {
        "raw_dir": str(RAW),
        "n_metadata_files": len(meta_files),
        "sessions_by_group": dict(sess_by_group),
        "sessions_by_subgroup": dict(sorted(sess_by_sub.items())),
        "metadata_top_level_keys": dict(top_keys),
        "task_keys": dict(task_keys),
        "session_keys": dict(session_keys),
        "application_entry_keys": dict(app_keys),
        "n_distinct_task_ids": len(task_titles),
        "task_ids": sorted(task_titles, key=lambda x: (str(type(x)), x)),
        "task_ids_with_more_than_one_title": multi_title,
        "task_ids_with_more_than_one_instruction_text": multi_instr,
        "task_group_values": dict(task_group_names),
        "success_by_group": {k: dict(v) for k, v in success_by_group.items()},
        "success_by_subgroup": {k: dict(v) for k, v in sorted(success_by_sub.items())},
        "failure_fields": {k: dict(v.most_common(60)) for k, v in failure_fields.items()},
        "session_duration_seconds": describe(duration),
        "desktop_events_total": sum(event_types.values()),
        "desktop_event_record_shapes": dict(event_shapes),
        "desktop_event_types": dict(event_types.most_common()),
        "desktop_trees_total_on_disk": sum(dt_on_disk_total),
        "desktop_trees_inside_session_window": sum(dt_per_session),
        "desktop_trees_by_group_on_disk": dict(dt_by_group),
        "desktop_trees_per_session_on_disk": describe(dt_on_disk_total),
        "desktop_trees_per_session": describe(dt_per_session),
        "desktop_trees_per_session_histogram": dict(sorted(C(min(x, 20) for x in dt_per_session).items())),
        "web_trees_total": sum(wt_per_session),
        "web_trees_by_group": dict(wt_by_group),
        "web_trees_per_session": describe(wt_per_session),
        "sessions_with_zero_trees_of_any_kind": sum(1 for a, b in zip(dt_per_session, wt_per_session) if a + b == 0),
        "desktop_node_keys": dict(desktop_node_keys),
        "desktop_nodes_per_tree": describe(nodes_per_tree),
        "desktop_max_depth_per_tree": dict(sorted(C(depth_per_tree).items())),
        "desktop_flat_text_chars_per_tree": describe(chars_per_tree),
        "web_node_keys": dict(web_node_keys),
        "web_nodes_per_tree": describe(web_nodes),
        "web_max_depth_per_tree": describe(web_depths),
        "web_text_chars_per_tree": describe(web_chars),
        "gap_seconds_between_consecutive_desktop_snapshots": describe(gaps_all),
        "share_of_consecutive_gaps_under_15s": round(sum(g < 15 for g in gaps_all) / len(gaps_all), 4) if gaps_all else None,
        "gap_seconds_between_snapshots_same_app_and_root_name": describe(gaps_same_root),
        "share_same_root_gaps_under_15s": round(sum(g < 15 for g in gaps_same_root) / len(gaps_same_root), 4) if gaps_same_root else None,
        "snapshot_vs_window_change": dict(focus_check),
        "seconds_from_last_desktop_snapshot_to_session_end": describe(tail_gap),
        "desktop_events_after_last_desktop_snapshot": describe(events_after_last),
        "sessions_with_no_events_after_last_snapshot": sum(1 for x in events_after_last if x == 0),
        "sessions_with_at_most_3_events_after_last_snapshot": sum(1 for x in events_after_last if x <= 3),
        "sessions_last_snapshot_within_5s_of_end": sum(1 for x in tail_gap if x <= 5),
        "disk_vs_metadata_mismatches": dict(mismatch),
        "pair_counts": {k: dict(v) for k, v in pair.items()},
        "pair_distinct_tasks": {k: len(v) for k, v in sorted(pair_tasks.items())},
        "last_confirm_event_names_wide": dict(confirm_names.most_common(40)),
        "root_name_of_last_snapshot_top30": dict(root_names_of_last.most_common(30)),
        "pair_examples": examples,
        "json_load_errors": errors,
        "web_trees_parsed": not args.skip_web,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, default=str)
    with open(OUT.with_name("data_report_sessions.jsonl"), "w", encoding="utf-8") as f:
        for r in per_session_rows:
            f.write(json.dumps(r) + "\n")
    print("wrote", OUT)
    print("sessions:", len(per_session_rows), "| desktop trees on disk:", sum(dt_on_disk_total),
          "| web trees:", sum(wt_per_session), "| json errors:", len(errors))


if __name__ == "__main__":
    sys.exit(main())
