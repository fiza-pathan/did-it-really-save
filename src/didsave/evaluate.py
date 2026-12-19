"""Phase 4: run every checker x model on the test split and write the results.

From the project root:

    python -m didsave.evaluate --backends local_full local_4bit
    python -m didsave.evaluate --limit 20 --checkers rules          # quick check, no GPU needed
    python -m didsave.evaluate --report-only --backends local_4bit  # rebuild the tables from the cache

Without --backends, every backend in config/models.toml is used.

Every model reply is cached in results/cache/<backend>.jsonl, keyed by the backend's
settings and the exact prompt. A rerun only asks the model what it has not answered
before, and a run that stops halfway continues where it stopped. Each backend runs in
its own child process, so its peak memory is measured on its own.

Outputs go to results/ for the full test split, and to results/partial/<name>/ when
--limit, --split or --sets narrow the run:
    results.csv   every checker x model x slice with scores and 95% intervals
    results.md    the same as readable tables, plus latency, memory and data notes
    charts/*.png  bar charts
    errors.jsonl  every wrong prediction and every unreadable model reply

A model reply that is not the requested JSON counts as a flag ("not done"): a checker
that cannot confirm completion must not let the task pass. Such replies are counted
in their own column and listed in errors.jsonl.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import functools
import hashlib
import json
import logging
import platform
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

from . import SEED
from .backends import backend_settings, load_backend, load_config
from .checkers import CHECKER_NAMES, DEFAULT_MAX_CHARS, ReplyFormatError, get_checker
from .checkers.rules import _SNAPSHOT_HEADER as SNAPSHOT_HEADER
from .metrics import METRICS, bootstrap_ci, scores

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
RESULTS_DIR = ROOT / "results"
CACHE_DIR = RESULTS_DIR / "cache"
RUNS_DIR = RESULTS_DIR / "runs"
SETS = ("a", "b", "c")
NO_MODEL = "none"  # the "backend" column for checkers that use no language model
BASELINE = "baseline_always_done"
AUDIT_PATH = ROOT / "data" / "annotations" / "checkability_audit.csv"
# Set B "near end" part: the last snapshot was taken at most this long before the session ended
FAIR_GAP_SECONDS = 30
BLANKET = "blanket_unsuccessful"  # AI agent runs marked failed as a group, not checked one by one


def _near_end(e: dict) -> bool:
    gap = e.get("seconds_last_snapshot_to_end")
    return gap is not None and gap <= FAIR_GAP_SECONDS


def _b_near_end(e: dict) -> bool:
    return e["set"] == "B" and _near_end(e) and e.get("label_source") != BLANKET


@functools.lru_cache(maxsize=4)
def audit_verdicts(path: Path) -> dict[str, str]:
    """Hand audit of Set C's cancelled screens: example id -> "yes" / "no" / "unsure"
    (is the unfinished task visible from that screen's text alone?). Empty if there is no audit."""
    if not path.is_file():
        return {}
    with open(path, encoding="utf-8", newline="") as f:
        return {r["id"]: r["outcome_visible"] for r in csv.DictReader(f)}


def _cancelled(e: dict, visible: str) -> bool:
    return e.get("variant") == "cancelled" and audit_verdicts(AUDIT_PATH).get(e["id"]) == visible


# Each set is reported on its own: (heading, which examples belong to it).
SLICES = {
    "set_C": ("Set C: our own recordings (main benchmark)", lambda e: e["set"] == "C"),
    "set_C_cancelled": ("Set C, only the screens where the final step was cancelled (all not done)",
                        lambda e: e["set"] == "C" and e.get("variant") == "cancelled"),
    "set_C_cancelled_checkable": ("Set C cancelled screens where the hand audit says the unfinished task is "
                                  "visible in the text", lambda e: _cancelled(e, "yes")),
    "set_C_cancelled_uncheckable": ("Set C cancelled screens where the hand audit says it is NOT visible in the "
                                    "text (no text-only checker can be expected to catch these)",
                                    lambda e: _cancelled(e, "no")),
    "set_C_cancelled_indirect": ("Set C cancelled screens with only indirect evidence (the setting is not in the "
                                 "text; Undo is empty, so nothing changed since the file was opened)",
                                 lambda e: _cancelled(e, "unsure")),
    "set_C_not_reopened": ("Set C without the screens whose dialog was closed by Cancel or OK and opened again "
                           "before recording, to show the saved state (those screens are a little artificial)",
                           lambda e: e["set"] == "C" and not e.get("reopened_dialog")),
    "set_C_apply_dialog": ("Set C tasks whose dialog stays open after the final Apply (before, cancelled and done "
                           "screens all show the dialog; only its contents tell them apart)",
                           lambda e: e["set"] == "C" and e.get("dialog_open_when_done")),
    "set_B": ("Set B: real sessions, all of them", lambda e: e["set"] == "B"),
    "set_B_near_end": (f"Set B, last snapshot at most {FAIR_GAP_SECONDS} s before the session ended, blanket "
                       "labels left out (the final screen is closer to the real end, but many outcomes are "
                       "still not visible)", _b_near_end),
    "set_B_agents": ("Set B, AI agent sessions (includes runs marked failed as a group, not checked one by one)",
                     lambda e: e["origin"] == "real_agent"),
    "set_B_agents_checked": ("Set B, AI agent sessions whose label was checked one by one",
                             lambda e: e["origin"] == "real_agent" and e.get("label_source") != BLANKET),
    "set_B_people": ("Set B, sessions by people (labels are self-reported)", lambda e: e["origin"] == "real_human"),
    "set_A": ("Set A: dataset screens just before and after the final click (sanity check: rules win by design; "
              "after merging identical screens, some after screens have no before screen)",
              lambda e: e["set"] == "A"),
}


log = logging.getLogger("didsave.evaluate")


# ---------------------------------------------------------------- examples

def load_examples(split: str = "test", sets=SETS, limit: int | None = None, seed: int = SEED,
                  data_dir: Path = DATA_DIR) -> list[dict]:
    """Examples of one split. With ``limit``, a fixed mix: sets take turns and labels alternate."""
    by_set = {}
    for name in sets:
        path = data_dir / f"set_{name}.jsonl"
        if not path.is_file():
            raise FileNotFoundError(f"{path} not found; rebuild the data with python -m didsave.build_dataset")
        with open(path, encoding="utf-8") as f:
            by_set[name] = [r for r in map(json.loads, f) if r["split"] == split]
    if limit is None:
        return [r for name in sets for r in by_set[name]]
    if limit < 1:
        raise ValueError("--limit must be at least 1")
    rng = random.Random(seed)
    pools = {}
    for name in sets:
        for label in ("not_done", "done"):
            pool = [r for r in by_set[name] if r["label"] == label]
            rng.shuffle(pool)
            pools[(name, label)] = pool
    picked = []
    while len(picked) < limit and any(pools.values()):
        for key in pools:
            if pools[key] and len(picked) < limit:
                picked.append(pools[key].pop())
    return picked


def cluster_of(example: dict) -> str:
    """Bootstrap unit: the task (examples of one task are not independent)."""
    return f"{example['set']}/{example['task_id']}"


# ---------------------------------------------------------------- reply cache

class CacheMiss(RuntimeError):
    """The report needs a model reply that was never generated."""


class ReplyCache:
    """Model replies stored one JSON line each, appended as soon as they arrive."""

    def __init__(self, path: Path):
        self.path = path
        self.entries: dict[str, dict] = {}
        if path.is_file():
            with open(path, encoding="utf-8") as f:
                for n, line in enumerate(f, 1):
                    if not line.strip():
                        continue
                    try:
                        entry = json.loads(line)
                    except json.JSONDecodeError as e:
                        raise ValueError(f"{path} line {n} is not valid JSON ({e.msg}). It was probably "
                                         "cut off when a run was stopped; delete that one line and rerun.") from e
                    self.entries[entry["key"]] = entry

    def get(self, key: str) -> dict | None:
        return self.entries.get(key)

    def put(self, entry: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.entries[entry["key"]] = entry


def cache_key(settings: dict, prompt: str, system: str | None, max_new_tokens: int | None) -> str:
    blob = json.dumps([settings, system, prompt, max_new_tokens], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class CachedBackend:
    """Wraps a backend: answers from the cache when it can, otherwise asks the model and stores
    the reply. Without an inner backend, a reply missing from the cache raises CacheMiss.

    ``seconds`` adds up the model time of the replies handed out since it was last reset; for
    cached replies it is the time the model took when the reply was first generated.
    """

    def __init__(self, name: str, settings: dict, cache: ReplyCache, inner=None):
        self.name, self.settings, self.cache, self.inner = name, settings, cache, inner
        self.seconds = 0.0
        self.generated = 0
        self.hits = 0

    def generate(self, prompt: str, system: str | None = None, max_new_tokens: int | None = None) -> str:
        key = cache_key(self.settings, prompt, system, max_new_tokens)
        hit = self.cache.get(key)
        if hit is not None:
            self.hits += 1
            self.seconds += hit["seconds"]
            return hit["reply"]
        if self.inner is None:
            raise CacheMiss(f"no cached reply from backend {self.name!r} for this prompt. Run the "
                            f"evaluation without --report-only for this backend first.")
        if hasattr(self.inner, "load"):
            self.inner.load()  # loading time is not part of any example's latency
        kwargs = {} if max_new_tokens is None else {"max_new_tokens": max_new_tokens}
        start = time.perf_counter()
        reply = self.inner.generate(prompt, system=system, **kwargs)
        seconds = time.perf_counter() - start
        self.cache.put({"key": key, "backend": self.name, "seconds": round(seconds, 3), "reply": reply})
        self.generated += 1
        self.seconds += seconds
        return reply


# ---------------------------------------------------------------- running checkers

def final_snapshot(text: str) -> str:
    """The last snapshot of a multi-snapshot text, header line included.

    Set B texts hold every snapshot of a session. Every checker is given only the last
    one, the final screen the brief asks about (the header says which app or web page
    it shows). Texts without snapshot headers (Sets A and C) are returned unchanged.
    """
    last = None
    for last in SNAPSHOT_HEADER.finditer(text):
        pass
    return text if last is None else text[last.start():]


def predict(checker, example: dict, cached: CachedBackend | None = None) -> dict:
    """One checker on one example's final screen. A reply in the wrong format is recorded, not raised."""
    if cached is not None:
        cached.seconds = 0.0
    cut_before = getattr(checker, "n_cut", 0)
    start = time.perf_counter()
    try:
        result = checker.check(example["task"], final_snapshot(example["a11y_text"]))
        error, raw = None, result["raw"]
    except ReplyFormatError as e:
        result, error, raw = None, str(e), e.raw
    wall = time.perf_counter() - start
    return {
        "id": example["id"],
        # an unreadable reply is scored as the wrong answer whatever the label, so it can
        # never count as a catch; it is also counted in the "bad replies" column
        "flagged": (example["label"] == "done") if result is None else not result["done"],
        "missing": None if result is None else result["missing"],
        "raw": raw,
        "bad_reply": error,
        "seconds": cached.seconds if cached is not None else wall,
        "cut": getattr(checker, "n_cut", 0) > cut_before,
    }


def run_backend(name: str, checkers: list[str], examples: list[dict], max_chars: int) -> None:
    """Ask one backend every question that is not cached yet (runs inside the child process)."""
    from .resources import peak_gpu_memory_mb, peak_memory_mb

    _, settings = backend_settings(name)
    inner = load_backend(name)
    cached = CachedBackend(name, settings, ReplyCache(CACHE_DIR / f"{name}.jsonl"), inner)
    total, done, new_examples, started = len(checkers) * len(examples), 0, 0, time.perf_counter()
    print(f"[{name}] {len(checkers)} checkers x {len(examples)} examples = {total} checks", flush=True)
    for checker_name in checkers:
        checker = get_checker(checker_name, cached, max_chars=max_chars)
        for ex in examples:
            before = cached.generated
            row = predict(checker, ex, cached)
            done += 1
            if cached.generated > before:
                new_examples += 1
                rate = (time.perf_counter() - started) / new_examples
                print(f"[{name}] {done}/{total} {checker_name:<16} {ex['id'][:44]:<44} {row['seconds']:6.1f} s"
                      f"{'  BAD REPLY' if row['bad_reply'] else ''}  (about {rate * (total - done) / 3600:.1f} h left"
                      f" if the rest is new)", flush=True)
            elif done % 100 == 0:
                print(f"[{name}] {done}/{total} (from cache)", flush=True)
    print(f"[{name}] finished: {cached.generated} new model replies, {cached.hits} from the cache", flush=True)
    if cached.generated:
        gpu = peak_gpu_memory_mb() if settings.get("type") == "transformers" else None  # a hosted model uses no local GPU
        record = {"finished_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                  "machine": platform.node(), "model": settings.get("model"),
                  "new_replies": cached.generated, "load_seconds": round(inner.load_seconds or 0, 1),
                  "peak_ram_mb": round(peak_memory_mb()), "peak_gpu_mb": None if gpu is None else round(gpu)}
        path = RUNS_DIR / f"{name}.json"
        runs = json.loads(path.read_text(encoding="utf-8"))["runs"] if path.is_file() else []
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"runs": runs + [record]}, indent=1), encoding="utf-8")
        print(f"[{name}] peak RAM {record['peak_ram_mb']} MB, peak GPU {record['peak_gpu_mb']} MB", flush=True)


def collect_predictions(checkers: list[str], backends: list[str], examples: list[dict],
                        max_chars: int) -> dict[tuple[str, str], list[dict]]:
    """Predictions of every checker x backend, model replies read from the cache only."""
    preds = {}
    for checker_name in checkers:
        if checker_name == "rules":
            checker = get_checker("rules")
            preds[("rules", NO_MODEL)] = [predict(checker, ex) for ex in examples]
            continue
        for name in backends:
            _, settings = backend_settings(name)
            cached = CachedBackend(name, settings, ReplyCache(CACHE_DIR / f"{name}.jsonl"))
            checker = get_checker(checker_name, cached, max_chars=max_chars)
            preds[(checker_name, name)] = [predict(checker, ex, cached) for ex in examples]
    return preds


# ---------------------------------------------------------------- report

def peak_memory(backend: str) -> tuple[int | None, int | None]:
    """Largest peak RAM and GPU memory over the recorded runs of a backend."""
    path = RUNS_DIR / f"{backend}.json"
    if backend == NO_MODEL or not path.is_file():
        return None, None
    runs = json.loads(path.read_text(encoding="utf-8"))["runs"]
    gpu = [r["peak_gpu_mb"] for r in runs if r["peak_gpu_mb"] is not None]
    return max(r["peak_ram_mb"] for r in runs), (max(gpu) if gpu else None)


def baseline_predictions(examples: list[dict]) -> list[dict]:
    """The "always says done" baseline: it never flags anything."""
    return [{"id": ex["id"], "flagged": False, "missing": None, "raw": "", "bad_reply": None, "seconds": 0.0,
             "cut": False} for ex in examples]


def score_rows(preds: dict, examples: list[dict], n_boot: int) -> list[dict]:
    rows = []
    for (checker_name, backend), predictions in preds.items():
        ram, gpu = peak_memory(backend)
        for slice_name, (_, keep) in SLICES.items():
            pairs = [(ex, p) for ex, p in zip(examples, predictions) if keep(ex)]
            if not pairs:
                continue
            not_done = [ex["label"] == "not_done" for ex, _ in pairs]
            flagged = [p["flagged"] for _, p in pairs]
            point = scores(not_done, flagged)
            ci = bootstrap_ci(not_done, flagged, [cluster_of(ex) for ex, _ in pairs], n_boot=n_boot)
            seconds = [p["seconds"] for _, p in pairs]
            row = {"checker": checker_name, "backend": backend, "slice": slice_name, "n": len(pairs),
                   "n_not_done": sum(not_done), "n_done": len(pairs) - sum(not_done),
                   "n_tasks": len({cluster_of(ex) for ex, _ in pairs})}
            for m in METRICS:
                row[m] = point[m]
                row[f"{m}_lo"], row[f"{m}_hi"] = ci[m] if ci[m] is not None else (None, None)
            row.update({"bad_replies": sum(p["bad_reply"] is not None for _, p in pairs),
                        "inputs_cut": sum(p["cut"] for _, p in pairs),
                        "median_seconds": statistics.median(seconds), "mean_seconds": statistics.fmean(seconds),
                        "peak_ram_mb": ram, "peak_gpu_mb": gpu})
            rows.append(row)
    return rows


def speed_rows(preds: dict) -> list[dict]:
    """Latency over every example, and peak memory, for each real checker (not the baseline)."""
    out = []
    for (checker_name, backend), predictions in preds.items():
        if checker_name == BASELINE:
            continue
        seconds = [p["seconds"] for p in predictions]
        ram, gpu = peak_memory(backend)
        out.append({"checker": checker_name, "backend": backend, "median_seconds": statistics.median(seconds),
                    "mean_seconds": statistics.fmean(seconds), "peak_ram_mb": ram, "peak_gpu_mb": gpu,
                    "inputs_cut": sum(p["cut"] for p in predictions), "n": len(predictions)})
    return out


def error_rows(preds: dict, examples: list[dict]) -> list[dict]:
    out = []
    for (checker_name, backend), predictions in preds.items():
        if checker_name == BASELINE:
            continue
        for ex, p in zip(examples, predictions):
            wrong = p["flagged"] != (ex["label"] == "not_done")
            if wrong or p["bad_reply"]:
                out.append({"checker": checker_name, "backend": backend, "id": ex["id"], "set": ex["set"],
                            "origin": ex["origin"], "task": ex["task"], "label": ex["label"],
                            "predicted": "not_done" if p["flagged"] else "done", "wrong": wrong,
                            "bad_reply": p["bad_reply"], "predicted_missing": p["missing"],
                            "label_missing_step": ex.get("missing_step"), "raw": p["raw"]})
    return out


def checkable_from_text(examples: list[dict], data_dir: Path = DATA_DIR,
                        audit_path: Path = AUDIT_PATH) -> dict:
    """Evidence on how often the outcome can be read from the screen text at all.

    * Set C "cancelled" recordings whose text is identical to the completed screen: no
      text-only checker can tell those apart (they are dropped from the data and counted).
    * Set B: how many sessions have their last snapshot close to the session's end.
    * The hand audit in data/annotations/checkability_audit.csv, if it exists.
    """
    build = json.loads((data_dir / "build_stats.json").read_text(encoding="utf-8"))["counts"]
    out = {"set_c_cancelled_kept": build.get("set_c_cancelled", 0),  # counters: absent means none
           "set_c_cancelled_same_as_done": build.get("set_c_cancelled_dropped_same_text_as_after", 0)}
    b = [e for e in examples if e["set"] == "B"]
    out["set_b_n"] = len(b)
    out["set_b_not_blanket"] = sum(1 for e in b if e.get("label_source") != BLANKET)
    out["set_b_last_snapshot_near_end"] = sum(1 for e in b if _b_near_end(e))
    out["set_b_merged"] = build.get("set_b_merged_duplicate_screens", 0)
    out["set_b_conflicting"] = build.get("set_b_identical_screens_with_different_labels", 0)
    out["set_a_merged"] = build.get("set_a_merged_duplicate_screens", 0)
    out["audit"] = None
    if audit_path.is_file():
        with open(audit_path, encoding="utf-8", newline="") as f:
            audit = list(csv.DictReader(f))
        out["audit"] = {key: sum(1 for r in audit if r["outcome_visible"] == key) for key in ("yes", "no", "unsure")}
        out["audit"]["n"] = len(audit)
    return out


def _pct(v) -> str:
    return "n/a" if v is None else f"{100 * v:.1f}%"


def _with_ci(row: dict, m: str) -> str:
    if row[m] is None:
        return "n/a"
    if row[f"{m}_lo"] is None:
        return _pct(row[m])
    return f"{_pct(row[m])} [{100 * row[f'{m}_lo']:.1f}, {100 * row[f'{m}_hi']:.1f}]"


def _model(backend: str) -> str:
    return "no model" if backend == NO_MODEL else backend


def markdown(rows: list[dict], speed: list[dict], checkable: dict, title_note: str) -> str:
    lines = [f"# Results{title_note}", "",
             "Each set is scored on its own; the sets are never pooled into one number, because they "
             "measure different things and Set A sessions also appear in Set B. Rates are percentages with "
             "bootstrap 95% intervals in brackets (whole tasks resampled). A flag means the checker said "
             f"\"not done\". The row `{BASELINE}` never flags anything: a checker has to beat it.", ""]
    for slice_name, (description, _) in SLICES.items():
        part = [r for r in rows if r["slice"] == slice_name]
        if not part:
            continue
        lines += [f"## {description}", "",
                  f"{part[0]['n']} examples ({part[0]['n_not_done']} not done, {part[0]['n_done']} done) "
                  f"from {part[0]['n_tasks']} tasks.", "",
                  "| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |",
                  "|---|---|---|---|---|---|---|"]
        for r in part:
            lines.append(f"| {r['checker']} | {_model(r['backend'])} | {_with_ci(r, 'catch_rate')} | "
                         f"{_with_ci(r, 'false_alarm_rate')} | {_with_ci(r, 'accuracy')} | {_with_ci(r, 'f1')} | "
                         f"{r['bad_replies']} |")
        lines.append("")
    lines += ["## Speed and memory", "",
              "Seconds per example are model generation time over every example (both model calls for the "
              "checklist); for rules they are the measured run time. Peak memory is the largest peak over the "
              "recorded runs of that model. Inputs cut = screen texts longer than the limit, shortened before "
              "reaching the model.", "",
              "| Checker | Model | Median s / example | Mean s / example | Peak RAM (MB) | Peak GPU (MB) | Inputs cut |",
              "|---|---|---|---|---|---|---|"]
    for r in speed:
        lines.append(f"| {r['checker']} | {_model(r['backend'])} | {r['median_seconds']:.3f} | "
                     f"{r['mean_seconds']:.3f} | {r['peak_ram_mb'] if r['peak_ram_mb'] is not None else 'n/a'} | "
                     f"{r['peak_gpu_mb'] if r['peak_gpu_mb'] is not None else 'n/a'} | "
                     f"{r['inputs_cut']} of {r['n']} |")
    c = checkable
    same = c["set_c_cancelled_same_as_done"]
    lines += ["", "## Can the outcome be read from the text at all?", ""]
    if same:
        lines.append(f"- Set C cancelled recordings left out of the data because their text was identical to the "
                     f"completed screen: {same}.")
    lines += [f"- Set B: leaving out the blanket labels, in {c['set_b_last_snapshot_near_end']} of "
              f"{c['set_b_not_blanket']} sessions the last snapshot was taken at most {FAIR_GAP_SECONDS} s before "
              "the session ended. In the rest, whatever happened at the end is not in the text. Even near the "
              "end, many outcomes (a saved file, a changed setting) are not visible in the final screen.",
              f"- Set B (dev and test together): {c['set_b_conflicting']} examples share both their task and their "
              "exact final screen text with an example of the opposite label, so no text-only checker can get all "
              "of them right.",
              f"- Duplicates (dev and test together): examples with the same task and the same final screen were "
              f"merged within each set (Set A: {c['set_a_merged']} merged, Set B: {c['set_b_merged']} merged); "
              "copies with different labels were all kept.",
              ("- Hand audit (data/annotations/checkability_audit.csv): not done yet." if c["audit"] is None else
               f"- Hand audit of Set C's cancelled screens (data/annotations/checkability_audit.csv), reading "
               f"only that screen's text: the task being unfinished was visible in {c['audit']['yes']} of "
               f"{c['audit']['n']}, not visible in "
               f"{c['audit']['no']}, unclear in {c['audit']['unsure']}."),
              "- An earlier version reported that 99.4% of before/after pairs differ in their text. A "
              "difference in text does not show that the outcome is visible (the two snapshots are often of "
              "different windows), so that number is no longer used.", "",
              "## What each set contains", "",
              "- Set C: before / after / cancelled recordings made for this project with full trees (values "
              "and states included). Personal folder and file names are replaced.",
              "- Set B: the data file holds every snapshot of a real session in time order, but every checker "
              "is given only the last snapshot (with its header line naming the app or web page). The label "
              "is the dataset's success field (self-reported by people; checked by hand or marked failed for "
              "AI agents).",
              "- Set A: pairs from the public dataset around the last Save/OK click. They were chosen because a "
              "confirm button is visible before and gone after, which is exactly what the rules checker looks "
              "for, so Set A is a sanity check that rules win by design, not a fair comparison. Many sessions "
              "had the identical before screen (the same Save As dialog), so after merging identical screens "
              "some after screens have no before screen and Set A is no longer half done, half not done.", ""]
    return "\n".join(lines)


BACKEND_COLORS = {NO_MODEL: "#8a8985", "local_full": "#2a78d6", "local_4bit": "#eb6834", "api": "#1baf7a"}
EXTRA_COLORS = ["#eda100", "#e87ba4", "#008300", "#6250d6"]
SURFACE, INK, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e1"
CHART_SLICES = ("set_C", "set_C_cancelled_checkable", "set_B", "set_B_near_end", "set_A")


def _style(ax, title: str) -> None:
    ax.set_facecolor(SURFACE)
    ax.set_title(title, color=INK, loc="left", fontsize=11)
    ax.set_ylim(0, 1.05)
    ax.yaxis.set_major_formatter(lambda v, _: f"{100 * v:.0f}%")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=0)


def charts(rows: list[dict], out_dir: Path) -> list[Path]:
    """One PNG per set: catch rate and false-alarm rate side by side, bars coloured by model."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    backends = list(dict.fromkeys(r["backend"] for r in rows))
    extra = iter(EXTRA_COLORS)
    colors = {b: BACKEND_COLORS.get(b) or next(extra) for b in backends}
    for slice_name in CHART_SLICES:
        part = [r for r in rows if r["slice"] == slice_name]
        if not part:
            continue
        checkers = list(dict.fromkeys(r["checker"] for r in part))
        fig, axes = plt.subplots(1, 2, figsize=(max(9, 2.4 * len(checkers)), 4.6), facecolor=SURFACE)
        width = 0.8 / len(backends)
        for ax, m, title in zip(axes, ("catch_rate", "false_alarm_rate"),
                                ("Catch rate (higher is better)", "False-alarm rate (lower is better)")):
            _style(ax, title)
            for j, b in enumerate(backends):
                xs, ys, lo, hi = [], [], [], []
                for i, c in enumerate(checkers):
                    r = next((r for r in part if r["checker"] == c and r["backend"] == b), None)
                    if r is None or r[m] is None:
                        continue
                    xs.append(i - 0.4 + width * (j + 0.5))
                    ys.append(r[m])
                    lo.append(r[m] - (r[f"{m}_lo"] if r[f"{m}_lo"] is not None else r[m]))
                    hi.append((r[f"{m}_hi"] if r[f"{m}_hi"] is not None else r[m]) - r[m])
                if xs:
                    ax.bar(xs, ys, width=width, color=colors[b], edgecolor=SURFACE, linewidth=2, label=_model(b))
                    ax.errorbar(xs, ys, yerr=[lo, hi], fmt="none", ecolor=MUTED, elinewidth=1, capsize=3)
            if all(r[m] is None for r in part):
                kind = "not-done" if m == "catch_rate" else "done"
                ax.text(0.5, 0.5, f"n/a: this set has no {kind} examples", transform=ax.transAxes,
                        ha="center", va="center", color=MUTED, fontsize=9)
            ax.set_xlim(-0.5, len(checkers) - 0.5)
            ax.set_xticks(range(len(checkers)), [c.replace("_", "\n") for c in checkers], color=INK, fontsize=8)
        # the legend comes from whichever panel has bars (a small sample can leave one panel empty)
        legend = {}
        for ax in axes:
            for handle, label in zip(*ax.get_legend_handles_labels()):
                legend.setdefault(label, handle)
        if legend:
            fig.legend(list(legend.values()), list(legend), frameon=False, labelcolor=INK, loc="lower center",
                       ncol=len(legend))
        fig.suptitle(SLICES[slice_name][0], color=INK, x=0.01, ha="left", fontsize=12)
        fig.tight_layout(rect=(0, 0.08, 1, 0.95))
        path = out_dir / f"{slice_name}.png"
        fig.savefig(path, dpi=150, facecolor=SURFACE)
        plt.close(fig)
        written.append(path)
    return written


def write_report(preds: dict, examples: list[dict], out_dir: Path, n_boot: int, title_note: str = "") -> list[dict]:
    unaudited = [e["id"] for e in examples
                 if e.get("variant") == "cancelled" and e["id"] not in audit_verdicts(AUDIT_PATH)]
    if unaudited:
        raise ValueError(f"cancelled examples missing from {AUDIT_PATH}: {unaudited}. Add a row for each "
                         "(outcome_visible yes / no / unsure) before writing the report.")
    preds = {(BASELINE, NO_MODEL): baseline_predictions(examples), **preds}
    rows = score_rows(preds, examples, n_boot)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in (out_dir / "charts").glob("*.png"):  # charts from an earlier layout of this report
        old.unlink()
    with open(out_dir / "results.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with open(out_dir / "errors.jsonl", "w", encoding="utf-8") as f:
        for e in error_rows(preds, examples):
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    (out_dir / "results.md").write_text(
        markdown(rows, speed_rows(preds), checkable_from_text(examples), title_note), encoding="utf-8")
    charts(rows, out_dir / "charts")
    return rows


# ---------------------------------------------------------------- command line

def configured_backends() -> list[str]:
    return [name for name, section in load_config().items() if isinstance(section, dict)]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Run every checker x model on the test split and write the results.")
    ap.add_argument("--backends", nargs="+", help="backend names from config/models.toml (default: all of them)")
    ap.add_argument("--checkers", nargs="+", default=CHECKER_NAMES, choices=CHECKER_NAMES)
    ap.add_argument("--sets", nargs="+", default=list(SETS), choices=SETS)
    ap.add_argument("--split", default="test", choices=["test", "dev"])
    ap.add_argument("--limit", type=int, help="use only this many examples (a fixed mix), for quick checks")
    ap.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS, help="cut screen text longer than this")
    ap.add_argument("--bootstrap", type=int, default=1000, help="bootstrap resamples (default 1000)")
    ap.add_argument("--report-only", action="store_true", help="only rebuild the tables from cached replies")
    ap.add_argument("--worker", help=argparse.SUPPRESS)  # internal: run one backend in this process
    args = ap.parse_args(argv)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=RESULTS_DIR / "evaluate.log", level=logging.INFO,
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    examples = load_examples(args.split, args.sets, args.limit)
    model_checkers = [c for c in args.checkers if c != "rules"]
    backends = (args.backends or configured_backends()) if model_checkers else []
    log.info("evaluate %s: %d examples, checkers %s, backends %s", vars(args), len(examples),
             args.checkers, backends)

    if args.worker:
        run_backend(args.worker, model_checkers, examples, args.max_chars)
        return
    if not args.report_only:
        for name in backends:
            cmd = [sys.executable, "-m", "didsave.evaluate", "--worker", name, "--checkers", *model_checkers,
                   "--sets", *args.sets, "--split", args.split, "--max-chars", str(args.max_chars)]
            if args.limit is not None:
                cmd += ["--limit", str(args.limit)]
            print(f"== backend {name}: running in its own process ==", flush=True)
            subprocess.run(cmd, check=True, cwd=ROOT)

    full = args.limit is None and args.split == "test" and tuple(args.sets) == SETS
    name = f"{args.split}_sets-{''.join(args.sets)}" + (f"_limit-{args.limit}" if args.limit is not None else "")
    out_dir = RESULTS_DIR if full else RESULTS_DIR / "partial" / name
    print("== scoring ==", flush=True)
    preds = collect_predictions(args.checkers, backends, examples, args.max_chars)
    write_report(preds, examples, out_dir, args.bootstrap, "" if full else f" ({name})")
    print(f"wrote {out_dir.relative_to(ROOT)}/results.csv, results.md, errors.jsonl and charts/", flush=True)


if __name__ == "__main__":
    main()
