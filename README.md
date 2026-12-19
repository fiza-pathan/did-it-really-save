# Did It Really Save?

**Checking whether a computer-use agent finished a task, from screen-reader text alone.**
CS541 course project (Fall 2026, Stevens Institute of Technology), Team 13: Fiza Pathan, Simran Lnu, Sai Bhavesh Karnam. Instructor: Prof. Zining Zhu.

Report: [`report/main.pdf`](report/main.pdf) (ACL format; LaTeX source in `report/`).

## The problem

AI agents that operate a computer sometimes skip the final Save, OK or Apply step and still say "Done". A sighted user sees the dialog still open; a blind user who relies on a screen reader only hears "Done" and loses the work.

## What we built

**Checklist v2**: a checker that reads only the accessibility-tree text of the final screen (what a screen reader reads) and answers **done**, **not done** (with what is missing) or **can't confirm**. It never clicks or saves anything.

1. Build an end-state checklist from the task and app only (no screen), stored once per task.
2. Add a per-app commit item (`config/commit_templates.toml`).
3. Verify each item with a quote that code checks against the screen text.
4. Combine: any violated item gives not done; any can't tell gives can't confirm; otherwise done.

## Main results (Set C, 79 held-out test screens, Claude Sonnet 5.5)

| Checker | Catch | False alarms* | Accuracy* |
|---|---|---|---|
| Always "done" | 0.0% | 0.0% | 35.4% |
| Rules (no model) | 54.9% | 10.7% | 67.1% |
| Plain question | 100% | 28.6% | 89.9% |
| Checklist v1 | 100% | 78.6% | 72.2% |
| Plain question v2 (can say "cannot tell") | 94.1% | 42.9% | 81.0% |
| **Checklist v2 (ours)** | **100%** | **57.1%** | **79.7%** |

\* For v2 checkers, "can't confirm" counts as a flag.

- The screen text shows the true state on 63 of 79 test screens. On those, the plain question is always right; all of its errors are on screens whose result is invisible (silent saves, "Undo"-only changes).
- Checklist v2 **never said "done" on an unfinished screen**; plain question v2 did 3 times. When v2 answered (71% of screens) it was right 98.2% of the time.
- Pre-registered hypotheses: H1 (fewer false alarms than v1) holds, p = 0.03; H2 does not hold; H3 (says "can't confirm" when the result is invisible) holds, 10 of 10.
- On real A11y-CUA final snapshots (Set B), every model checker scores below "always done", because those snapshots rarely show the outcome.

## Repository layout

```
src/didsave/            data building, checkers, backends, evaluation
  checkers/llm_v2.py    checklist v2, plain question v2, ablations
  run_v2.py             runner for the v2 checkers (reply cache, spending guard)
  analyze_v2.py         pre-registered analysis -> results/v2/summary.md
config/                 models.toml, rules.toml, commit_templates.toml
data/processed/         Sets A, B, C (dev/test split by task, seed 541)
data/annotations/       checkability audit (audit_v2_setc_test.csv) and earlier audits
annotation/             blind spot-check page and answers
checklists/v2/          stored checklists, one per task
results/                v1 results (results.csv, errors.jsonl, cache/)
results/v2/             v2 predictions, cached replies, summary, charts
docs/                   pre-registration, plan, gap analysis, annotation guide, original README
report/                 final report (LaTeX + PDF)
tests/                  118 tests
WORKLOG.md              every step of the final phase
```

## Reproduce

Python 3.11. All numbers rebuild from the cached model replies, with no API calls:

```bash
pip install -e ".[dev]"
python -m pytest -q
python -m didsave.evaluate --report-only --backends claude local_full local_4bit
python -m didsave.run_v2 --report-only --checkers checklist_v2 simple_v2 checklist_v2_abl_no_quote --sets c --split test
python -m didsave.analyze_v2
```

New runs need `ANTHROPIC_API_KEY` set in the environment (`pip install anthropic==2.14.0`).

## Data and licence

Uses the public Reduced A11y-CUA dataset (CC BY 4.0; downloaded by `scripts/download_data.py`, not included). Set C was recorded by the team; personal names and account paths were removed. Raw recordings are not included.

The original project README (data pipeline, Sets A–C, first results) is in `docs/README_original.md`.
