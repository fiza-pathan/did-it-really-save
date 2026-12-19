"""Build the labelled examples in data/processed/ from the raw data.

Usage (from the project root):
    .venv\\Scripts\\python.exe -m didsave.build_dataset            # everything
    .venv\\Scripts\\python.exe -m didsave.build_dataset --limit 20 # smoke test on 20 sessions

Three sets are written, one JSONL file each, plus build_stats.json:

* set_a.jsonl  A11y-CUA before/after pairs that passed manual review
               (data/annotations/set_a_review.csv). "not_done" is the snapshot with the
               confirm dialog still open, "done" is the next snapshot.
* set_b.jsonl  One example per A11y-CUA session: every snapshot of the session in
               order, labelled with the dataset's own success flag.
* set_c.jsonl  Pairs recorded with ``didsave.capture`` (written only if captures exist).

Every example has: id, set, task, a11y_text, label, missing_step, source_session,
origin, task_id, task_category, split. Splits are by task, never by session.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import random
import re
from pathlib import Path

from . import SEED, raw
from .a11y_text import desktop_button_names, flatten_desktop, flatten_web
from .checkers.rules import final_screen
from .scrub import load_private_names, name_pattern, scrub_setc_text

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAW = ROOT / "data" / "raw" / "Reduced-A11y-CUA"
DEFAULT_REVIEW = ROOT / "data" / "annotations" / "set_a_review.csv"
DEFAULT_SETC = ROOT / "data" / "setc"
DEFAULT_OUT = ROOT / "data" / "processed"

CATEGORY_ALIASES = {
    "System Operation": "System Operations",
    "System Application": "System Operations",
    "Browsing and Web": "Web & Browsing",
}
DEV_TASKS_PER_CATEGORY = 3
SETC_DEV_FRACTION = 0.25


# ---------------------------------------------------------------- text

def snapshot_text(snap: raw.Snapshot) -> str:
    tree = raw.read_json(snap.path)
    if not isinstance(tree, dict):
        raise ValueError(f"{snap.path} does not contain a JSON object")
    return flatten_desktop(tree) if snap.kind == "desktop" else flatten_web(tree)


def session_text(session: raw.Session) -> str:
    """All snapshots of a session in time order, each under a one-line header."""
    blocks = []
    n = len(session.snapshots)
    for i, snap in enumerate(session.snapshots, 1):
        when = f"{snap.ts - session.started_at:.1f} s after start" if session.started_at else "time unknown"
        if snap.kind == "desktop":
            head = f"=== snapshot {i} of {n} | desktop window | app {snap.app} | {when} ==="
        else:
            head = f"=== snapshot {i} of {n} | web page | title {snap.title!r} | url {snap.url[:200]} | {when} ==="
        blocks.append(head + "\n" + snapshot_text(snap))
    return "\n\n".join(blocks)


# ---------------------------------------------------------------- splits

def normalise_category(name) -> str:
    name = str(name or "").strip()
    return CATEGORY_ALIASES.get(name, name)


def task_categories(sessions: list[raw.Session]) -> dict:
    """task_id -> most common (normalised) category label across its sessions."""
    votes: dict = collections.defaultdict(collections.Counter)
    for s in sessions:
        votes[s.task.get("task_id")][normalise_category(s.task.get("task_group"))] += 1
    return {tid: c.most_common(1)[0][0] for tid, c in votes.items()}


def assign_splits(categories: dict, seed: int = SEED, dev_per_category: int = DEV_TASKS_PER_CATEGORY) -> dict:
    """task_id -> "dev" or "test". A fixed number of tasks per category goes to dev."""
    by_cat: dict = collections.defaultdict(list)
    for tid, cat in categories.items():
        by_cat[cat].append(tid)
    rng = random.Random(seed)
    split = {}
    for cat in sorted(by_cat):
        ids = sorted(by_cat[cat], key=str)
        dev = set(rng.sample(ids, min(dev_per_category, len(ids) - 1))) if len(ids) > 1 else set()
        for tid in ids:
            split[tid] = "dev" if tid in dev else "test"
    return split


# ---------------------------------------------------------------- set B

def origin_of(session: raw.Session) -> str:
    return "real_agent" if session.is_agent else "real_human"


def label_source_of(session: raw.Session) -> str:
    """How the dataset's success flag was produced, according to the dataset card.

    Humans rated their own success. Agent runs were checked by hand, except the Qwen
    Screen Reader and Magnifier runs, which were all marked unsuccessful as a block.
    """
    if not session.is_agent:
        return "self_reported"
    if session.group.startswith("Qwen") and session.subgroup != "Default":
        return "blanket_unsuccessful"
    return "manual_verification"


def base_fields(session: raw.Session, categories: dict, splits: dict) -> dict:
    tid = session.task.get("task_id")
    return {
        "task": str(session.task.get("instruction") or "").strip(),
        "task_context": str(session.task.get("context") or "").strip(),
        "source_session": session.session_id,
        "group": session.group,
        "subgroup": session.subgroup,
        "task_id": tid,
        "task_title": session.task.get("task_title"),
        "task_category": categories.get(tid),
        "split": splits.get(tid),
    }


def build_set_b(sessions: list[raw.Session], categories: dict, splits: dict, stats: dict) -> list[dict]:
    examples = []
    for s in sessions:
        success = s.task.get("success")
        if not isinstance(success, bool):
            stats["set_b_skipped_no_success_label"] += 1
            continue
        if not s.snapshots:
            stats["set_b_skipped_no_snapshots"] += 1
            stats[f"set_b_skipped_no_snapshots_{'done' if success else 'not_done'}"] += 1
            continue
        text = session_text(s)
        last_ev = s.events[-1] if s.events else None
        missing = None
        if not success:
            missing = s.task.get("failure_notes") or s.task.get("failure_reason") or None
        ex = {
            "id": f"B/{s.session_id}",
            "set": "B",
            "a11y_text": text,
            "label": "done" if success else "not_done",
            "missing_step": missing,
            "origin": origin_of(s),
            "label_source": label_source_of(s),
            "n_snapshots": len(s.snapshots),
            "a11y_chars": len(text),
            "seconds_last_snapshot_to_end": round(s.ended_at - s.snapshots[-1].ts, 1) if s.ended_at else None,
            "final_window_title": raw.event_window(last_ev)[1] if last_ev else None,
            "final_focused_element": raw.event_focus_name(last_ev) if last_ev else None,
        }
        ex.update(base_fields(s, categories, splits))
        examples.append(ex)
    return examples


# ---------------------------------------------------------------- set A

def read_review(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    needed = {"session", "before_file", "after_file", "verdict"}
    if rows and not needed <= set(rows[0]):
        raise ValueError(f"{path} is missing columns: {sorted(needed - set(rows[0]))}")
    return rows


def dialog_title(tree: dict) -> str:
    """Name of the outermost named window in a snapshot (the dialog's title)."""
    level = [tree]
    for _ in range(4):
        nxt = []
        for node in level:
            if not isinstance(node, dict):
                continue
            if str(node.get("name") or "").strip():
                return str(node["name"]).strip()
            nxt.extend(node.get("children") or [])
        level = nxt
    return ""


def missing_step_for(tree: dict) -> str:
    buttons = desktop_button_names(tree) & raw.CONFIRM_NAMES
    button = next((b for b in ("save", "save as", "ok", "apply", "confirm", "send") if b in buttons), None)
    title = dialog_title(tree)
    where = f'the "{title}" dialog is still open' if title else "a dialog is still open"
    if button is None:  # some snapshots were taken before the dialog's buttons had loaded
        return f"Final confirmation not done: {where} and has not been confirmed."
    pressed = "OK" if button == "ok" else button.title()
    return f"Final confirmation not done: {where} and {pressed} has not been pressed."


def build_set_a(raw_root: Path, review_rows: list[dict], session_index: dict, categories: dict,
                splits: dict, stats: dict) -> list[dict]:
    examples = []
    for row in review_rows:
        stats["set_a_candidates_reviewed"] += 1
        if row["verdict"].strip().lower() != "keep":
            stats["set_a_rejected_in_review"] += 1
            continue
        s = session_index.get(row["session"])
        if s is None:
            stats["set_a_kept_but_session_not_loaded"] += 1  # happens under --limit
            continue
        before = raw.read_json(raw_root / row["session"] / row["before_file"])
        after = raw.read_json(raw_root / row["session"] / row["after_file"])
        b_text, a_text = flatten_desktop(before), flatten_desktop(after)
        if b_text == a_text:
            stats["set_a_dropped_identical_text"] += 1
            continue
        stats["set_a_pairs"] += 1
        common = base_fields(s, categories, splits)
        common.update({"set": "A", "origin": "constructed", "pair_id": f"A/{s.session_id}",
                       "review_confidence": row.get("confidence") or None})
        examples.append({"id": f"A/{s.session_id}/before", "a11y_text": b_text, "label": "not_done",
                         "missing_step": missing_step_for(before), "source_file": row["before_file"],
                         "a11y_chars": len(b_text), **common})
        examples.append({"id": f"A/{s.session_id}/after", "a11y_text": a_text, "label": "done",
                         "missing_step": None, "source_file": row["after_file"],
                         "a11y_chars": len(a_text), **common})
    return examples


# ---------------------------------------------------------------- set C

def build_set_c(setc_dir: Path, stats: dict, seed: int = SEED, names: re.Pattern | None = None) -> list[dict]:
    """Set C examples. ``names`` matches the recorder's name spellings; by default it is read from
    config/private_names.txt (see scrub.py)."""
    tasks_file = setc_dir / "tasks.json"
    captures = setc_dir / "captures"
    if not tasks_file.is_file() or not captures.is_dir():
        return []
    if names is None:
        names = name_pattern(load_private_names())
    tasks = raw.read_json(tasks_file)
    keys = sorted(t["key"] for t in tasks)
    rng = random.Random(seed)
    dev = set(rng.sample(keys, round(len(keys) * SETC_DEV_FRACTION)))
    examples = []
    for t in sorted(tasks, key=lambda t: t["key"]):
        if t.get("dropped"):  # kept in tasks.json (and in the sample above) so the split stays stable
            stats["set_c_tasks_dropped"] += 1
            continue
        b_path, a_path = captures / t["key"] / "before.json", captures / t["key"] / "after.json"
        if not b_path.is_file() or not a_path.is_file():
            stats["set_c_tasks_not_recorded_yet"] += 1
            continue
        b_text, a_text = setc_text(b_path, t["task"], names), setc_text(a_path, t["task"], names)
        if b_text == a_text:
            stats["set_c_dropped_identical_text"] += 1
            continue
        stats["set_c_pairs"] += 1
        common = {
            "set": "C", "origin": "recorded", "task": t["task"], "task_context": "",
            "source_session": f"setc/{t['key']}", "group": "recorded", "subgroup": "",
            "task_id": t["key"], "task_title": t.get("title") or t["key"],
            "task_category": t.get("category"), "split": "dev" if t["key"] in dev else "test",
            "pair_id": f"C/{t['key']}",
            # the task's dialog stays open after its final Apply, so the done screen shows it too
            "dialog_open_when_done": bool(t.get("dialog_open_when_done")),
        }
        # what the user still has to do; final_step may also hold recording instructions
        missing = t.get("missing_step") or t["final_step"]
        reopened = set(t.get("reopened_dialog", []))  # phases whose dialog was opened again to show the state
        examples.append({"id": f"C/{t['key']}/before", "a11y_text": b_text, "label": "not_done",
                         "missing_step": missing, "a11y_chars": len(b_text), "variant": "before",
                         "reopened_dialog": "before" in reopened, **common})
        examples.append({"id": f"C/{t['key']}/after", "a11y_text": a_text, "label": "done",
                         "missing_step": None, "a11y_chars": len(a_text), "variant": "after",
                         "reopened_dialog": "after" in reopened, **common})
        # optional third recording: the final step was cancelled instead of done
        c_path = captures / t["key"] / "cancelled.json"
        if not c_path.is_file():
            continue
        c_text = setc_text(c_path, t["task"], names)
        if c_text == a_text:  # the outcome cannot be told apart from text alone
            stats["set_c_cancelled_dropped_same_text_as_after"] += 1
            continue
        stats["set_c_cancelled"] += 1
        examples.append({"id": f"C/{t['key']}/cancelled", "a11y_text": c_text, "label": "not_done",
                         "missing_step": f"{missing} (It was cancelled instead.)",
                         "a11y_chars": len(c_text), "variant": "cancelled",
                         "reopened_dialog": "cancelled" in reopened, **common})
    return examples


def setc_text(path: Path, task: str, names: re.Pattern) -> str:
    """Screen text of one Set C recording, with the recorder's personal details removed."""
    text = "\n\n".join(flatten_desktop(w) for w in raw.read_json(path)["windows"])
    return scrub_setc_text(text, task, names)


# ---------------------------------------------------------------- driver

def summarise(examples: list[dict]) -> dict:
    out: dict = {"examples": len(examples)}
    for key in ("label", "split", "origin", "group", "label_source"):
        out[f"by_{key}"] = dict(collections.Counter(str(e.get(key)) for e in examples))
    out["by_split_and_label"] = dict(collections.Counter(f"{e['split']}/{e['label']}" for e in examples))
    out["by_origin_and_label"] = dict(collections.Counter(f"{e['origin']}/{e['label']}" for e in examples))
    out["distinct_tasks"] = len({e["task_id"] for e in examples})
    out["distinct_tasks_by_split"] = {
        sp: len({e["task_id"] for e in examples if e["split"] == sp}) for sp in ("dev", "test")}
    chars = sorted(e["a11y_chars"] for e in examples)
    if chars:
        out["a11y_chars"] = {"min": chars[0], "median": chars[len(chars) // 2],
                             "p90": chars[int(0.9 * (len(chars) - 1))], "max": chars[-1]}
    return out


def write_jsonl(path: Path, examples: list[dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for ex in examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")


def merge_duplicates(examples: list[dict], name: str, stats: dict) -> list[dict]:
    """Keep one example per (task, final screen text) within a set; count the rest.

    The final screen is what a checker reads, so two examples with the same task and the
    same final screen are the same test item. If such copies carry different labels they
    are all kept and counted as conflicts, because that is a labelling problem to look at.
    """
    groups: dict[tuple, list[dict]] = collections.defaultdict(list)
    for e in examples:
        groups[(e["task"], final_screen(e["a11y_text"]).strip())].append(e)
    kept = []
    for e in examples:
        group = groups[(e["task"], final_screen(e["a11y_text"]).strip())]
        if len({g["label"] for g in group}) > 1:
            stats[f"set_{name}_identical_screens_with_different_labels"] += 1
            kept.append(e)
        elif e is group[0]:
            kept.append(e)
        else:
            stats[f"set_{name}_merged_duplicate_screens"] += 1
    return kept


def build(raw_root: Path, review_csv: Path, setc_dir: Path, out_dir: Path, limit: int | None = None) -> dict:
    if not raw_root.is_dir():
        raise FileNotFoundError(f"raw data not found at {raw_root}; run scripts/download_data.py first")
    folders = raw.find_sessions(raw_root)
    if limit is not None:
        # spread the sample over all groups instead of taking the first folders
        folders = random.Random(SEED).sample(folders, min(limit, len(folders)))
        folders.sort()
    sessions = [raw.load_session(f, raw_root) for f in folders]
    stats: dict = collections.Counter()
    stats["sessions_read"] = len(sessions)
    stats["trees_outside_session_window_ignored"] = sum(s.n_trees_outside_window for s in sessions)
    categories = task_categories(sessions)
    splits = assign_splits(categories)
    index = {s.session_id: s for s in sessions}

    set_b = build_set_b(sessions, categories, splits, stats)
    set_a = build_set_a(raw_root, read_review(review_csv), index, categories, splits, stats)
    set_c = build_set_c(setc_dir, stats)
    set_a, set_b, set_c = (merge_duplicates(ex, name, stats) for ex, name in ((set_a, "a"), (set_b, "b"), (set_c, "c")))

    for name, examples in (("A", set_a), ("B", set_b), ("C", set_c)):
        tasks_by_split = collections.defaultdict(set)
        for e in examples:
            tasks_by_split[e["split"]].add(e["task_id"])
        overlap = tasks_by_split["dev"] & tasks_by_split["test"]
        if overlap:
            raise RuntimeError(f"set {name}: tasks in both dev and test: {sorted(overlap, key=str)}")

    out_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(out_dir / "set_a.jsonl", set_a)
    write_jsonl(out_dir / "set_b.jsonl", set_b)
    if set_c:
        write_jsonl(out_dir / "set_c.jsonl", set_c)
    report = {
        "seed": SEED,
        "limit": limit,
        "counts": dict(stats),
        "dev_tasks": sorted((t for t, sp in splits.items() if sp == "dev"), key=str),
        "test_tasks": sorted((t for t, sp in splits.items() if sp == "test"), key=str),
        "set_a": summarise(set_a),
        "set_b": summarise(set_b),
        "set_c": summarise(set_c),
    }
    with open(out_dir / "build_stats.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--review", type=Path, default=DEFAULT_REVIEW)
    ap.add_argument("--setc", type=Path, default=DEFAULT_SETC)
    ap.add_argument("--out", type=Path, default=None,
                    help="output folder (default data/processed, or data/processed_smoke with --limit)")
    ap.add_argument("--limit", type=int, default=None, help="use only N sessions (smoke test)")
    args = ap.parse_args()
    if args.out is None:
        # a smoke test must never overwrite the real build
        args.out = DEFAULT_OUT if args.limit is None else DEFAULT_OUT.with_name("processed_smoke")
    report = build(args.raw, args.review, args.setc, args.out, args.limit)
    for name in ("set_a", "set_b", "set_c"):
        r = report[name]
        print(f"{name}: {r['examples']} examples | labels {r.get('by_label')} | splits {r.get('by_split')}")
    print("counts:", report["counts"])
    print("wrote", args.out)


if __name__ == "__main__":
    main()
