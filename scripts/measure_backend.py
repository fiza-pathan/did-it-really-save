"""Smoke-test one language-model backend on a few dev examples and measure it.

Usage (from the project root, after closing large programs such as Chrome):
    .venv\\Scripts\\python.exe scripts\\measure_backend.py --backend local_4bit --limit 5

For each checker it reports: seconds per example, how many replies were not the
requested JSON, and how many answers were right. At the end it reports how long the
model took to load and the peak memory of this process. Only the dev split is used.
Results are also written to results/smoke/<backend>.json.
"""
from __future__ import annotations

import argparse
import json
import platform
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from didsave import SEED  # noqa: E402
from didsave.backends import load_backend  # noqa: E402
from didsave.checkers import MODEL_CHECKERS, ReplyFormatError, get_checker  # noqa: E402
from didsave.resources import peak_gpu_memory_mb, peak_memory_mb  # noqa: E402


def dev_sample(limit: int, seed: int = SEED) -> list[dict]:
    """A fixed mix of dev examples: done and not_done alternate, and the sets take turns."""
    rng = random.Random(seed)
    pools = {}
    for name in ("a", "b", "c"):
        with open(ROOT / "data" / "processed" / f"set_{name}.jsonl", encoding="utf-8") as f:
            rows = [r for r in map(json.loads, f) if r["split"] == "dev"]
        for label in ("not_done", "done"):
            pool = [r for r in rows if r["label"] == label]
            rng.shuffle(pool)
            pools[(name, label)] = pool
    picked = []
    while len(picked) < limit and any(pools.values()):
        for name in ("a", "b", "c"):
            for label in ("not_done", "done"):
                if pools[(name, label)] and len(picked) < limit:
                    picked.append(pools[(name, label)].pop())
    return picked


def run(backend, examples: list[dict], checkers: list[str], max_chars: int) -> dict:
    report = {}
    for name in checkers:
        checker = get_checker(name, backend, max_chars=max_chars)
        rows = []
        for ex in examples:
            start = time.perf_counter()
            try:
                result, error = checker.check(ex["task"], ex["a11y_text"]), None
            except ReplyFormatError as e:
                result, error = None, str(e)[:300]
            seconds = time.perf_counter() - start
            right = None if result is None else (result["done"] == (ex["label"] == "done"))
            rows.append({"id": ex["id"], "label": ex["label"], "seconds": round(seconds, 1),
                         "done": None if result is None else result["done"],
                         "missing": None if result is None else result["missing"], "right": right,
                         "bad_reply": error})
            print(f"  {name:<17} {ex['id'][:42]:<42} {seconds:6.1f} s  "
                  f"{'BAD REPLY' if error else ('right' if right else 'wrong')}", flush=True)
        report[name] = {"examples": rows, "inputs_cut": checker.n_cut}
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--backend", required=True, help="a backend name from config/models.toml")
    ap.add_argument("--limit", type=int, default=5, help="number of dev examples (default 5)")
    ap.add_argument("--checkers", nargs="+", default=list(MODEL_CHECKERS), choices=list(MODEL_CHECKERS))
    ap.add_argument("--max-chars", type=int, default=24_000, help="cut screen text longer than this")
    args = ap.parse_args()

    backend = load_backend(args.backend)
    examples = dev_sample(args.limit)
    print(f"{len(examples)} dev examples, backend {args.backend}; loading the model...", flush=True)
    backend.load()
    print(f"loaded in {backend.load_seconds:.0f} s, peak memory so far {peak_memory_mb():.0f} MB", flush=True)
    report = run(backend, examples, args.checkers, args.max_chars)

    summary = {"backend": args.backend, "model": backend.model_id, "n_examples": len(examples),
               "load_seconds": round(backend.load_seconds, 1), "peak_memory_mb": round(peak_memory_mb()),
               "peak_gpu_memory_mb": None if (g := peak_gpu_memory_mb()) is None else round(g),
               "machine": platform.node(), "checkers": {}}
    for name, part in report.items():
        rows = part["examples"]
        ok = [r for r in rows if r["bad_reply"] is None]
        summary["checkers"][name] = {
            "median_seconds": sorted(r["seconds"] for r in rows)[len(rows) // 2],
            "bad_replies": len(rows) - len(ok), "right": sum(bool(r["right"]) for r in ok),
            "inputs_cut": part["inputs_cut"]}
    out = ROOT / "results" / "smoke" / f"{args.backend}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "details": report}, indent=1, ensure_ascii=False),
                   encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
