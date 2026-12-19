# Checklist v2: method spec and pre-registered analysis plan

**Project:** Did It Really Save? (Team 13, CS541)
**Status:** DRAFT. The team agrees it, then it is committed to the repo **before** any v2 run on test data.
**Builds on:** Sai's `didsave` package. Part B confirmed it reproduces exactly: 108/108 tests pass, and every published number rebuilds from the cache.
**Answers:** Prof. Zhu point 1 ("specify checklist construction"; the method vs evaluation split) and point 1b (grouped held-out tasks, test run once).

---

## 0. Why v2 exists (one paragraph for the talk and report)

Checklist v1 caught every unfinished Set C screen but raised false alarms on 22 of 28 finished screens (78.6%). The plain question raised them on 8 of 28 (28.6%). In 18 of v1's 22 false alarms, the failing item described a **temporary state**, not the end state. Examples: "the Save dialog shows contact.pdf", "cell B2 is selected", "the Name field shows Alex". v1 also had no way to say "can't tell", so any item it couldn't verify became a false alarm. Only 4 of the 22 came from the fixed commit item.

v2 changes exactly these points. It does not tune the prompt freely on test results.

---

## 1. What the checker outputs (the "solution" a blind user gets)

Three answers, always with a reason:

| Output | Meaning | Message to the user |
|---|---|---|
| `done` | Every checklist item has quoted evidence on screen | "Done: the title shows notice.docx and no dialog is open." |
| `not_done` | At least one item is contradicted by quoted evidence | "Not done: the Save As window is still open." |
| `cant_tell` | Nothing contradicts the task, but the screen text cannot confirm it | "Can't confirm from the screen: the export leaves no visible trace. Please check the file." |

The checker **flags only**. It never clicks, types or saves.

**Reading:** `cant_tell` is the honest answer for the silent-save and Undo-only screens that caused all 8 of the plain question's false alarms.

---

## 2. Inputs

| Input | Source |
|---|---|
| Task text | `example["task"]` (unchanged) |
| App name | Set C: `tasks.json` → `app`. A11y-CUA: `tasks-list.json` → `Applications`. One app → its template; several apps → the template of the app named last; unknown → the generic template |
| Final screen text | `final_snapshot(example["a11y_text"])`, cut at 24,000 characters (unchanged, so it matches v1 and the baselines) |

---

## 3. Step A: building the checklist (once per task, stored)

### 3.1 Plan call

- **Input:** task text plus app name only. The model **never sees a screen** at this step.
- **Model:** Claude Sonnet 5.5, same settings as the existing `claude` backend.
- **Output:** 1–4 **task items**, as JSON `{"items": ["..."]}`.

### 3.2 Rules the plan prompt states (verbatim in the prompt)

1. Each item states something that is **true on the screen after the task is finished**, in the app's main window.
2. **Not allowed:**
   - a dialog, menu, picker or panel that is open *during* the task (it is normally closed when the task is done);
   - selection, cursor or focus position;
   - text typed into a field that is cleared after Submit/Send;
   - past actions ("user clicked…", "file was saved…");
   - locations or values that a finished screen does not normally display (folder paths, export settings).
3. **File names:** describe the base name only. For example "the title contains *notice*", not "the title shows notice.docx", because extensions are often hidden.
4. If the task's result is **not normally visible** in the main window (export, print to PDF, screenshot save, a setting applied silently), write exactly one item: `"OUTCOME NOT VISIBLE: <what would need checking>"`. This item can never be "satisfied". It can only be `cant_tell` or contradicted.
5. Do not write any confirmation or commit item. The code adds it (§4).

### 3.3 Storage

- Write one JSON file per task to `checklists/v2/{set}/{task_id}.json` (items, app, template id, model, prompt hash).
- **Every backend uses the same stored checklist** (plan Step 5a.5). Only the verify step changes per backend.
- Checklists are generated **automatically** and are **not edited by hand**. A human may *read* dev checklists only.

---

## 4. The commit item comes from a per-app template

The code appends exactly one commit item, chosen by app category. Templates live in `config/commit_templates.toml`.

| Template | Apps | Commit item is **violated** if the text shows… | **Satisfied** if… | **Can't tell** if… |
|---|---|---|---|---|
| `document_save` | Notepad, Word, Excel, PowerPoint, Paint | a Save / Save As / "Do you want to save" window; a window title starting with `*`; an "unsaved" marker | the app's main window is present with no such window or marker | the app's main window is not in the text, or the text was cut |
| `settings_apply` | Control Panel / Settings dialogs, File Explorer options, Mouse, Sound, Screen saver | the dialog shows an **enabled** Apply button and the change is not reflected | the dialog is closed, **or** Apply is present with `[disabled]` (the change was already applied) | states are not recorded (all A11y-CUA desktop trees) and the dialog is open |
| `file_manager` | File Explorer (rename, new folder, read-only) | a name field still in edit mode; a confirm dialog waiting | the item shows its new name/state outside edit mode | the folder view is not in the text |
| `web_form` | Chrome / Edge pages with forms | the form still shows a Submit/Send button with the entered values and no confirmation | a confirmation or success message is shown | the page is not in the text |
| `browser_dialog` | Browser save / print to PDF | a Save As or Print dialog is open | the dialog is closed (the outcome itself is usually `OUTCOME NOT VISIBLE`) | the page is not in the text |
| `generic` | anything else | any window with a confirm button and a cancel button side by side (same rule as the rules checker's `button_pair`) | no such window | the app's window is not in the text |

**Where the templates come from:** general Windows UI behaviour plus **dev** screens only. Note that `screensaver_wait`, a dev task, already shows the settings dialog left open after Apply. Each template line is written down with the dev example that motivated it.

---

## 5. Step B: checking each item

One verify call per example. The model receives the numbered items (task items plus commit item), the task and the final screen text.

For **each item** the model returns:

```json
{"item": 1, "verdict": "satisfied" | "violated" | "cant_tell", "quote": "<exact line(s) copied from the screen text>"}
```

**Quote rule** (checked by code, not trusted):
- `satisfied` and `violated` **must** have a quote that appears in the screen text. Matching ignores case and runs of whitespace.
- A missing quote or one not found in the text automatically becomes **`cant_tell`**.
- For an *absence* claim (e.g. "no dialog open"), the quote is the line of the main window that the claim is about.
- `OUTCOME NOT VISIBLE` items: any `satisfied` verdict becomes **`cant_tell`**.

---

## 6. Step C: combining the item verdicts (fixed, written in code)

1. Any item `violated` → **`not_done`**. The reason is the first violated item plus its quote.
2. Otherwise, any item `cant_tell` → **`cant_tell`**. The reason is the first such item.
3. Otherwise → **`done`**.

**Unreadable reply** (bad JSON, wrong item count): retry **once** with the same prompt. If it fails again → `cant_tell`, and it is also counted in `bad_replies`.

---

## 7. Baselines get the same three-way option

| Checker | Change from v1 |
|---|---|
| `baseline_always_done` | none |
| `rules` | none (deterministic). It returns `cant_tell` only on empty text |
| `simple_prompt_v2` | the answer may be "yes", "no" or "cannot tell" |
| `generic_verifier_v2` | adds `"complete": "cannot tell"`. The uncertainty-phrase override maps to `cant_tell` instead of incomplete |
| v1 checkers | **kept and reported unchanged** from Sai's cache, as the "before" reference |

---

## 8. Ablations (switches in code, one change each)

| Ablation id | What changes |
|---|---|
| `abl_no_commit` | no commit item is appended |
| `abl_generic_commit` | every app uses the `generic` template (tests whether the per-app templates matter) |
| `abl_no_quote` | quotes are requested but not checked |
| `abl_process_items` | plan rules 3.2(2) and 3.2(4) are removed (closest to v1) |
| `abl_no_canttell` | `cant_tell` is not allowed; the model must pick satisfied or violated |

All are run on the Set C test split with the Claude backend, **in the same single final run**.

---

## 9. Tuning protocol (dev only), then freeze

1. **Data you may look at while building v2:** Set C dev (21 screens, 8 tasks), Set A dev (10), Set B dev (283), and the stored dev checklists.
2. **No test example, test checklist or test result is opened** until the freeze.
3. **At most 3 prompt revisions.** Each one is logged in `docs/v2_changelog.md`: what changed, which dev error motivated it, and the dev scores before and after.
4. **Freeze:**
   - Commit prompts, templates, checklist files and this document.
   - Tag the commit `v2-frozen`.
   - Record the sha256 of `llm.py`, `commit_templates.toml` and `checklists/v2/`.
   - The test run must use exactly these hashes. The cache key already makes any later edit visible.
5. **Test run once.** If a bug is found after the run, fix it, rerun once, and report both runs.

---

## 10. Pre-registered analysis plan

### 10.1 Ground truth for checkability (needed before the test run)

Two team members label independently (**not** Sai, **not** an AI), seeing **only the task and the screen text**, no diff view:
- all 100 Set C screens;
- a stratified sample of 100 Set B screens.

Labels: `shows_done` / `shows_not_done` / `cant_tell`. A `cant_tell` gets a reason: depth cut-off, not the final screen, outcome silent, app exposes nothing, other.

Report Cohen's kappa, then resolve disagreements. A screen is **checkable** if the resolved label matches its dataset label. If it contradicts the label, it goes on the **label conflict** list, reported separately.

### 10.2 Metrics (selective and forced modes)

- **Coverage** = share of screens answered `done` or `not_done`.
- **Selective** catch rate, false-alarm rate and accuracy, on answered screens only.
- **Forced mode:** `cant_tell` counts as a flag (not done). For a blind user an unconfirmed task should be treated as unconfirmed. This makes v2 directly comparable to v1.
- **Grounded explanation rate** = share of `not_done` answers whose quote is found in the screen text. This metric is specific to the method.
- Intervals: 95% bootstrap resampling by task, 1,000 draws, seed 541 (existing code).
- Paired comparison: exact McNemar on the same screens, two-sided, α = 0.05.

### 10.3 Primary comparison

Set C test, **checkable** screens, Claude Sonnet 5.5, forced mode: **checklist v2 vs simple_prompt_v2**.

### 10.4 Hypotheses and success criterion (written before any v2 test run)

- **H1 (the fix works).** Checklist v2 has a lower forced false-alarm rate than checklist v1 on the Set C test finished screens. McNemar p < 0.05.
- **H2 (v2 is worth using).** On checkable Set C test screens, checklist v2:
  - catches ≥ 95% of unfinished screens; **and**
  - has a forced false-alarm rate no higher than simple_prompt_v2's.
- **H3 (honest abstention).** On finished screens labelled `cant_tell` in §10.1, checklist v2 answers `cant_tell` more often than `not_done`.

**Success criterion:** v2 is called a success if H1 and H2 hold.

If H2 fails, the result is reported as *"structure does not beat a plain question on text-only completion checking"*. That outcome is presented with equal weight, as is any outcome on H3.

### 10.5 Secondary analyses (reported, not used to declare success)

- Per-app results on Set C.
- Results on the checkable Set B sample.
- Ablations (§8).
- RQ3: Qwen3.5-**9B** bf16 vs NF4 (configured in `models.toml`) with checklist v2 and simple_prompt_v2 on Set C test. Report catch, false alarms, coverage, bad replies, speed and memory. The question: does 4-bit miss more unfinished tasks?
- Checkability rate (RQ1) by set, by app and by reason.

### 10.6 What gets disclosed

- The test split was used repeatedly while Set C was built and corrected.
- The v1 test errors were read before v2 was designed. v2's changes follow the plan's Step 5 rules and dev examples, and every change is logged.
- No "agent said Done but skipped Save" cases exist in A11y-CUA; Set C simulates them.
- The local model is NF4, not AWQ.

---

## 11. Implementation tasks for Sai (file by file)

| File | Change |
|---|---|
| `src/didsave/checkers/llm.py` | New `ChecklistV2Checker` (plan → stored file, verify, combine); `SimplePromptV2`, `GenericVerifierV2` with `cant_tell`; ablation switches |
| `config/commit_templates.toml` | The six templates in §4, plus an app → template map |
| `src/didsave/checkers/base.py` | `quote_in_text(quote, text)`, ignoring case and whitespace; a three-way result type |
| `src/didsave/build_checklists.py` (new) | Builds and stores `checklists/v2/` for all tasks; the dev/test split is respected for *viewing* only |
| `src/didsave/evaluate.py` | Three-way predictions; coverage, selective and forced metrics; grounded explanation rate; McNemar; checkable / uncheckable / label-conflict slices from the new audit; per-app slices; retry-once for bad replies; fix the bad-reply docstring |
| `src/didsave/metrics.py` | Coverage, selective scores, exact McNemar |
| `data/annotations/audit_v2_{annotator}.csv` | Two independent label files, plus a script that computes kappa and the resolved labels |
| `tests/` | Tests for quote matching, combining, template selection, McNemar and coverage |
| `docs/v2_changelog.md`, `docs/annotation_guide.md` | New |

---

## 12. Order of work

1. The team agrees this document. Then commit it **unchanged** as the pre-registration.
2. In parallel:
   - Sai implements §11;
   - Fiza and Simran write the annotation guide and label the screens independently (§10.1).
3. Tune on dev only (§9), at most 3 revisions, logged.
4. Freeze (§9.4): the audit labels and the v2 code are both frozen.
5. Single final run: v2 + baselines v2 + ablations with Claude; v2 + simple_prompt_v2 with 9B full and 4-bit.
6. Analysis exactly as in §10, then the error taxonomy, the talk and the report.
