"""Run the version-2 checkers (three answers) and store one prediction per example.

From the project root, with ANTHROPIC_API_KEY set in the shell:

    python -m didsave.run_v2 --checkers checklist_v2 simple_v2 --sets c --split test
    python -m didsave.run_v2 --dry-run ...          # counts and cost estimate, no API calls

Replies are cached in results/v2/cache/<backend>.jsonl (same cache format as evaluate.py), so a
stopped run continues where it stopped and every number can be rebuilt without new calls
(--report-only). A spending guard stops the run when the estimated cost of NEW calls passes
--budget-usd.

Output: results/v2/predictions/<split>_<checker>.jsonl, one line per example.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path

from .backends import backend_settings, load_backend
from .checkers.llm_v2 import V2_CHECKERS, make_v2_checker
from .evaluate import CachedBackend, CacheMiss, ReplyCache, final_snapshot, load_examples

ROOT = Path(__file__).resolve().parents[2]
V2_DIR = ROOT / "results" / "v2"
TASKS_C = ROOT / "data" / "setc" / "tasks.json"
TASKS_A11Y = ROOT / "data" / "meta" / "tasks-list.json"

log = logging.getLogger("didsave.run_v2")


def app_lookup() -> dict:
    apps = {}
    if TASKS_C.is_file():
        for t in json.loads(TASKS_C.read_text(encoding="utf-8")):
            apps[("C", str(t["key"]))] = t.get("app")
    if TASKS_A11Y.is_file():
        for t in json.loads(TASKS_A11Y.read_text(encoding="utf-8")):
            for s in ("A", "B"):
                apps[(s, str(t["Task ID"]))] = t.get("Applications")
    return apps


class SpendGuard:
    """Reads the backend's usage log and stops when new calls pass the budget."""

    def __init__(self, usage_path: Path, budget: float, price_in: float, price_out: float):
        self.path, self.budget, self.pin, self.pout = usage_path, budget, price_in, price_out
        self.start = self._lines()

    def _lines(self) -> int:
        return sum(1 for _ in open(self.path, encoding="utf-8")) if self.path.is_file() else 0

    def spent(self) -> tuple[float, int, int, int]:
        if not self.path.is_file():
            return 0.0, 0, 0, 0
        with open(self.path, encoding="utf-8") as f:
            rows = [json.loads(line) for n, line in enumerate(f) if n >= self.start and line.strip()]
        tin = sum(r.get("input_tokens") or 0 for r in rows)
        tout = sum(r.get("output_tokens") or 0 for r in rows)
        return tin / 1e6 * self.pin + tout / 1e6 * self.pout, tin, tout, len(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--checkers", nargs="+", default=["checklist_v2", "simple_v2"], choices=V2_CHECKERS)
    ap.add_argument("--backend", default="claude")
    ap.add_argument("--sets", nargs="+", default=["c"])
    ap.add_argument("--split", default="test")
    ap.add_argument("--budget-usd", type=float, default=3.5)
    ap.add_argument("--price-in", type=float, default=3.0, help="USD per million input tokens")
    ap.add_argument("--price-out", type=float, default=15.0, help="USD per million output tokens")
    ap.add_argument("--report-only", action="store_true", help="use cached replies only")
    ap.add_argument("--dry-run", action="store_true", help="count examples and estimate cost; no calls")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout),
                                  logging.FileHandler(ROOT / "results" / "v2_run.log", encoding="utf-8")])

    examples = load_examples(split=args.split, sets=tuple(args.sets))
    apps = app_lookup()
    log.info("%d examples (sets %s, split %s), checkers %s", len(examples), args.sets, args.split, args.checkers)

    if args.dry_run:
        chars = sum(len(final_snapshot(e["a11y_text"])[:24000]) for e in examples)
        tok_in = chars / 3.5 + 600 * len(examples)
        per = tok_in / 1e6 * args.price_in + 250 * len(examples) / 1e6 * args.price_out
        print(f"examples: {len(examples)}; estimated cost per checker pass: ${per:.2f} "
              f"(~{tok_in/1e3:.0f}k input tokens); budget ${args.budget_usd:.2f}")
        return 0

    name, settings = backend_settings(args.backend)
    inner = None if args.report_only else load_backend(args.backend)
    cache = ReplyCache(V2_DIR / "cache" / f"{name}.jsonl")
    backend = CachedBackend(name, settings, cache, inner)
    guard = SpendGuard(ROOT / "results" / "api_usage" / f"{name}.jsonl", args.budget_usd, args.price_in, args.price_out)

    out_dir = V2_DIR / "predictions"
    out_dir.mkdir(parents=True, exist_ok=True)
    stopped = False
    for cname in args.checkers:
        checker = make_v2_checker(cname, backend)
        rows = []
        for i, ex in enumerate(examples, 1):
            cost, tin, tout, calls = guard.spent()
            if cost > args.budget_usd:
                log.error("budget reached: $%.2f spent on %d new calls; stopping before %s %s",
                          cost, calls, cname, ex["id"])
                stopped = True
                break
            app = apps.get((ex["set"], str(ex["task_id"])))
            start = time.perf_counter()
            try:
                res = checker.check(ex["task"], final_snapshot(ex["a11y_text"]), app=app,
                                    task_id=f"{ex['set']}/{ex['task_id']}")
            except CacheMiss as e:
                log.error("%s", e)
                return 2
            rows.append({"checker": cname, "backend": name, "id": ex["id"], "set": ex["set"],
                         "task_id": str(ex["task_id"]), "app": app, "variant": ex.get("variant"),
                         "label": ex["label"], "split": ex["split"], **{k: res.get(k) for k in
                         ("verdict", "reason", "quote", "items", "bad_reply")},
                         "seconds": round(time.perf_counter() - start, 3)})
            if i % 10 == 0:
                log.info("%s: %d/%d done; new-call cost so far $%.2f", cname, i, len(examples), guard.spent()[0])
        path = out_dir / f"{args.split}_{cname}.jsonl"
        with open(path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        counts = {v: sum(r["verdict"] == v for r in rows) for v in ("done", "not_done", "cant_tell")}
        log.info("%s: wrote %d predictions to %s %s; bad replies %d", cname, len(rows), path, counts,
                 sum(bool(r["bad_reply"]) for r in rows))
        if stopped:
            break
    cost, tin, tout, calls = guard.spent()
    log.info("new API calls: %d, input tokens %d, output tokens %d, estimated cost $%.2f", calls, tin, tout, cost)
    return 1 if stopped else 0


if __name__ == "__main__":
    raise SystemExit(main())
