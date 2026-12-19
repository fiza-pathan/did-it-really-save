# Did It Really Save?

A text-only completion checker for computer-use agents (CS 541 course project).

Computer-use agents often do almost all of a task, skip the final confirming step (Save /
OK / Apply / Send) and still report "Done". A blind user who only hears "Done" cannot tell
that the work was lost. This project builds and evaluates a **checker**: given the task and
the accessibility-tree text of the final screen (what a screen reader reads), it says
whether the task is really finished and, if not, what is missing.

- **Text only.** The checker never sees screenshots or pixels.
- **It only flags.** It never clicks, types or saves anything.
- **Research question:** is screen-reader text alone enough to detect an unfinished task,
  and can a small compressed model do it well enough to run privately on the user's own
  computer?

## Main result

On Set C (our own recordings, the main benchmark; 79 test screens from 28 tasks):

| Checker | Model | Catch rate | False-alarm rate | Accuracy |
|---|---|---|---|---|
| always says "done" (baseline) | none | 0.0% | 0.0% | 35.4% |
| rules | none | 54.9% [43.1, 66.7] | 10.7% [0.0, 25.0] | 67.1% [60.8, 73.4] |
| simple_prompt | Qwen3.5-2B, full precision | 94.1% [84.3, 100.0] | 100.0% [100.0, 100.0] | 60.8% [53.8, 65.4] |
| simple_prompt | Qwen3.5-2B, 4-bit | 92.2% [84.3, 98.1] | 100.0% [100.0, 100.0] | 59.5% [54.4, 63.9] |
| generic_verifier | Qwen3.5-2B, full precision | 51.0% [36.2, 64.7] | 39.3% [21.4, 57.1] | 54.4% [44.6, 65.0] |
| generic_verifier | Qwen3.5-2B, 4-bit | 19.6% [9.6, 29.2] | 14.3% [3.6, 28.6] | 43.0% [35.9, 50.0] |
| checklist | Qwen3.5-2B, full precision | 39.2% [27.8, 52.7] | 42.9% [25.0, 60.7] | 45.6% [36.8, 53.8] |
| checklist | Qwen3.5-2B, 4-bit | 54.9% [42.0, 67.3] | 67.9% [50.0, 85.7] | 46.8% [38.6, 56.0] |
| simple_prompt | claude-sonnet-5-5 (API) | 100.0% [100.0, 100.0] | 28.6% [14.3, 46.4] | 89.9% [82.9, 95.1] |
| generic_verifier | claude-sonnet-5-5 (API) | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 72.2% [67.1, 77.2] |
| checklist | claude-sonnet-5-5 (API) | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 72.2% [67.1, 77.5] |

Catch rate = share of unfinished screens flagged (higher is better). False-alarm rate =
share of finished screens wrongly flagged (lower is better). Brackets are bootstrap 95%
intervals, resampling whole tasks.

What this shows:

1. **The text is usually enough.** A large hosted model asked the simplest question
   (simple_prompt) caught every unfinished task and reached 89.9% accuracy.
2. **A 2B model on the user's own computer is not enough yet.** Qwen3.5-2B answers "not
   done" to almost everything; no prompt makes it better than the simple rules.
   Compressing it to 4 bits saves GPU memory (3.1 GB instead of 5.5 GB) but is not faster
   and gives more unreadable replies (91 vs 49 of 2,796 checks; a bad checklist plan is
   reused for every screen of its task, so it counts once per screen).
3. **The checklist method did not help.** With the hosted model it raised false alarms
   (78.6% vs 28.6%): its last item, "final Save/OK/Apply/Send confirmed", fails on
   finished screens that show no visible confirmation.
4. **All 8 false alarms of the hosted model with simple_prompt are finished screens with no
   visible proof of the result:** silent saves (browser_print_pdf, snip_save,
   word_export_pdf) and settings visible only through the Undo list or not at all
   (excel_data_validation, paint_resize, ppt_footer_all, ppt_slide_size, word_line_spacing).
   See `docs/recording_protocol.md`, "Known limitations".

Limits of these numbers: the hosted model was run on Set C only, not on Sets A and B; Set C
is small (79 screens, 28 tasks), so the intervals are wide; all Set C recordings come from
one Windows computer and one person. Full tables, including Sets A and B and every slice,
are in `results/a6000_full_run/results.md` (rules and Qwen3.5-2B) and
`results/partial/test_sets-c/results.md` (claude-sonnet-5-5).

## The data

| Set | What it is | Test examples |
|---|---|---|
| A | Screens from the public A11y-CUA dataset just before and after the last Save/OK click. A sanity check: they were chosen because a confirm button is visible before and gone after, which is exactly what the rules look for. | 24 |
| B | The final screen of real sessions from A11y-CUA (people and AI agents), with the dataset's success label. Many final screens do not show the outcome at all. | 829 |
| C | Our own recordings of 36 tasks in Notepad, Paint, Word, Excel, PowerPoint, Clock, Snipping Tool, File Explorer, Windows settings and Chrome: the screen before the final step, after the final step was cancelled, and after it was done. Every file outcome was checked by a script and every settings outcome by reading the registry. | 79 |

Dataset: [berkeley-hci/Reduced-A11y-CUA](https://huggingface.co/datasets/berkeley-hci/Reduced-A11y-CUA)
on Hugging Face, pinned to revision `26ee1103f74436cb7051543ba65d0c57902c0eb6`.
The dev/test split is by task, so no task appears in both.

Documents:

- `docs/data_report.md`: what is in the public dataset (Phase 0).
- `docs/recording_protocol.md`: how Set C was recorded, and its known limitations.
- `docs/data_checks.md`: checks of the download and of the processed data.
- `data/annotations/checkability_audit.csv`: hand audit of every Set C cancelled screen
  (can the unfinished task be seen in the text?).

## The checkers

All four share one interface: `check(task, a11y_text) -> {"done", "missing", "raw"}`.

1. **rules** (`src/didsave/checkers/rules.py`, `config/rules.toml`): no AI. Not done if a
   Save / OK / Apply / Confirm / Send dialog or an unsaved-changes marker is still present.
2. **simple_prompt**: asks the model "Is this finished? Answer yes or no, and say what is
   missing."
3. **generic_verifier**: a strict general-purpose completion verifier, adapted to text from
   the Completeness Verifier of VLAA-GUI (Han et al., arXiv:2604.21375); what was borrowed
   and what was not is listed in `src/didsave/checkers/llm.py`.
4. **checklist** (our method): the model first turns the task into a short checklist whose
   last item is always "final Save/OK/Apply/Send confirmed", then checks each item against
   the text.

Every checker sees only the final screen. Screen texts longer than 24,000 characters are
shortened (first 40%, last 60%) and counted in the "Inputs cut" column. A reply that is not
the requested JSON is scored as wrong, whatever the label.

## Models

Chosen in `config/models.toml` (model names live only there):

| Backend | Model | Notes |
|---|---|---|
| `local_full` | Qwen/Qwen3.5-2B, bfloat16 | Hugging Face transformers, greedy decoding, thinking off |
| `local_4bit` | Qwen/Qwen3.5-2B, 4-bit NF4 | bitsandbytes |
| `claude` | claude-sonnet-5-5 | Anthropic API; key from `ANTHROPIC_API_KEY`. Current Claude models accept no temperature and keep thinking on; effort `low` is used. |
| `gemini` | gemini-3.8-flash | Google API; key from `GEMINI_API_KEY`. Configured but not run: the model returned "high demand" errors on 2026-11-30. |

Every model reply is cached in `results/cache/<backend>.jsonl`, keyed by the prompt and the
model settings, so rerunning a command never asks the model the same question twice.

## Setup

Python 3.11 is required. From the project folder:

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Optional parts (pinned in `pyproject.toml`):

- `.[models]` for the local models (torch, transformers, accelerate, bitsandbytes). On a
  Linux GPU machine, install the torch build that matches its CUDA version.
- `.[api]` for the hosted models (anthropic, google-genai).
- `.[capture]` for recording new Set C screens on Windows.

Run the tests (they need no GPU, no network and no API key):

```
.venv\Scripts\python.exe -m pytest
```

## Rebuilding the data

```
.venv\Scripts\python.exe scripts\download_data.py
.venv\Scripts\python.exe -I scripts\inspect_data.py
.venv\Scripts\python.exe -m didsave.build_dataset
```

1. `download_data.py` downloads the pinned dataset revision to `data/raw/` (about 3 GB).
2. `inspect_data.py` recounts what is in the download and writes
   `docs/data_report_numbers.json`, the source of every number in `docs/data_report.md`.
3. `build_dataset` writes `data/processed/set_a.jsonl`, `set_b.jsonl`, `set_c.jsonl` and
   `build_stats.json`. Set A uses the hand review in `data/annotations/set_a_review.csv`,
   whose candidates came from `python -m didsave.set_a_candidates`.

Set C is built from the raw recordings in `data/setc/captures`, which contain the
recorder's personal names. The build replaces them using `config/private_names.txt`, a
local file that is never shared, so only the recorder can rebuild Set C; everyone else uses
the scrubbed `data/processed/set_c.jsonl`. How new Set C screens are recorded is described
in `docs/recording_protocol.md` (tools: `python -m didsave.capture` and
`scripts/setc_work.py`).

To browse every example by hand, run `.venv\Scripts\python.exe scripts\make_data_viewer.py`
and open `data/processed/data_viewer.html` in a browser.

## Reproducing the results

Always name the backends: without `--backends`, every model in `config/models.toml` is
run, including the paid API models.

Quick check on 20 examples (a fixed mix of all sets):

```
.venv\Scripts\python.exe -m didsave.evaluate --backends local_4bit --limit 20
```

**Rules and Qwen3.5-2B, full test split** (`results/a6000_full_run/`). This was run on a
Linux machine with an NVIDIA RTX 6000 Ada (48 GB), one model per GPU, then combined from
the cache:

```
CUDA_VISIBLE_DEVICES=1 .venv/bin/python -m didsave.evaluate --backends local_full --checkers rules simple_prompt generic_verifier checklist
CUDA_VISIBLE_DEVICES=2 .venv/bin/python -m didsave.evaluate --backends local_4bit --checkers rules simple_prompt generic_verifier checklist
.venv/bin/python -m didsave.evaluate --report-only --backends local_full local_4bit
```

Without a second GPU, one command does both one after the other:
`python -m didsave.evaluate --backends local_full local_4bit`.

**claude-sonnet-5-5 on Set C** (`results/partial/test_sets-c/`). On Windows, in PowerShell:

```
& .\scripts\run_claude.ps1 --sets c
```

The script asks for the Anthropic API key without showing it and keeps it only in that
window. With the replies cached, `--report-only` rebuilds the tables without any API call.

Each run writes:

- `results.md`: every table, per set and per slice, with bootstrap 95% intervals;
- `results.csv`: the same numbers in one table;
- `errors.jsonl`: every wrong prediction, for error analysis;
- `charts/*.png`: catch rate and false-alarm rate per set;
- `runs/<backend>.json`: model load time and peak RAM / GPU memory.

Token counts of every API call are logged in `results/api_usage/<backend>.jsonl`.

## Project layout

```
config/          models.toml, rules.toml (private_names.txt stays local)
data/            raw download, Set C recordings, annotations, processed sets
docs/            data report, recording protocol, data checks
results/         reports, charts, error lists, reply cache
scripts/         download, inspection, Set C helpers, run scripts for the API models
src/didsave/     data building, checkers, model backends, evaluation
tests/           pytest tests with small hand-written fixtures
```

## Sources

- A11y-CUA dataset and paper: arXiv:2602.09310
- "Are We There Yet?": arXiv:2609.00524
- VLAA-GUI (generic_verifier): arXiv:2604.21375
- OSWorld: arXiv:2404.07972; Windows Agent Arena: arXiv:2409.08264;
  AgentRewardBench: arXiv:2504.08942 (recording practices, see `docs/recording_protocol.md`)
- Datasheets for Datasets: arXiv:1803.09010
