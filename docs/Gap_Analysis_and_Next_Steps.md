# Did It Really Save? Sai's project compared with our plan and Prof. Zhu's feedback

**Sources:** `Did_It_Really_Save_Full_Plan.md`, Prof. Zhu's feedback, `INVENTORY.md`, `INVESTIGATION.md` (Part A). Every number below comes from `INVESTIGATION.md`.

---

## 1. Decision: build on Sai's work, don't restart

Sai's pipeline already covers most of the hard, slow parts correctly:

- **Data loading is correct.** The published A11y-CUA success rates reproduce exactly (84.6%, 78.3%, 41.7%).
- **The split is by task**, with a code assertion that no task appears in both dev and test.
- **All four checkers plus an always-"done" floor exist.**
- **Bootstrap intervals resample by task.**
- **Every model reply is cached**, so re-scoring old runs costs nothing.
- **About 105 tests** cover the code.
- **Set C exists.** These are Sai's own 100 recorded screens (before / cancelled / after) across 36 tasks. This matters more than it looks: the public dataset has **zero** sessions where an agent skipped the final step, so Set C is the only place our core scenario can be tested.

Starting over would cost weeks and end in the same place. What's missing is the **method upgrade, the validation and the analysis**. That is exactly what Prof. Zhu asked for, and all of it can be added on top of Sai's work.

---

## 2. What the results actually say (the research story has changed)

These findings should shape the final talk and report.

1. **Our proposed checklist loses to a plain question** (Set C test, 79 screens, Claude Sonnet 5.5):

   | Checker | Accuracy | False alarms |
   |---|---|---|
   | Plain question | 89.9% | 28.6% |
   | Checklist | 72.2% | 78.6% |
   | Rules | 67.1% | 10.7% |
   | Always "done" | 35.4% | — |

   All three Claude checkers catch 100% of unfinished screens. Every one of the plain question's 8 false alarms is also among the checklist's 22. A paired McNemar test gives p ≈ 0.0001.

2. **Why the checklist fails, which is also the fix.** In 18 of its 22 false alarms, the failing item describes a temporary state rather than the end state, for example "the Save dialog shows contact.pdf", "cell B2 is selected" or "the Name field shows Alex". Only 4 come from the fixed final item. Sai's README blames that final item, which is wrong. The checklist also can't answer "can't tell", so any item it can't verify becomes a false alarm.
   → The method was never built the way our plan's Step 5 specifies: end-state items only, per-app commit templates, "can't tell", and required quotes. **Building it properly is the "solution" Prof. Zhu is asking for.**

3. **The errors that remain are mostly about checkability, not detection.** The plain question's 8 false alarms are finished screens where the result simply isn't visible in the text: silent saves (PDF export, snip) and changes that only show up as an Undo entry. This makes **RQ1 (checkability)** a central finding and gives a concrete recommendation for app makers: expose save/export state in the accessibility tree.

4. **Set B (real A11y-CUA final screens) can't be used to measure detection.** Every model checker scores below always-"done" (76.7%), and Claude flags 97–100% of screens. 76% of desktop trees hit the dataset's 4-level depth cap and carry no states or values. **Reading:** Set B is evidence for RQ1 ("real recordings rarely reveal completion"), not a detection benchmark.

5. **Set A is circular.** Rules score 100% by construction. Keep it as a sanity check only.

6. **The local model results don't answer RQ3 yet.** The 2B model flags everything (false-alarm rate of 100% with the plain question). Its 4-bit version produces more unreadable replies (91 vs 49). The 9B model is configured but was never run.

---

## 3. Status of each plan step and feedback point

Status levels: **✅ Done & usable · 🟡 Partial: reuse and extend · ❌ Missing: must build · ⚠️ Needs disclosure or fixing**

| Plan step / feedback | Status | Reuse as-is | Must add or fix |
|---|---|---|---|
| **1** Research question; method vs evaluation | 🟡 | Main question matches | Adopt RQ1–RQ3 explicitly; present the checklist v2 as *the method* and the rest as baselines |
| **2** Dataset | ✅ / ⚠️ | Pipeline, Sets A/B/C, text conversion, success-rate reproduction | State that the "omitted final confirmation" subset is **impossible** (0 such failure reasons), so Set C substitutes for it; report or remove Set B's 62 duplicates with conflicting labels |
| **3** Snapshot validation (**Prof 2**) | ❌ (mostly) | The 29-row Set C cancelled-screen audit as a pilot | Two **independent human** annotators, task + text only (no diff view); reason categories; **kappa**; cover **all Set C screens, including the finished ones** (where the false alarms are) plus a **Set B sample by app**; checkability rate per app |
| **4** Grouped held-out split (**Prof 1b**) | ✅ code / ⚠️ process | Task split, seed 541, assertion | Disclose that the test split was run 23 times while data was being fixed; tune v2 on **dev only**; ideally record **fresh held-out tasks** (§4, B2) |
| **5** Checklist construction (**Prof 1a**) | 🟡 | Two-call build/check structure, task-only planning, cache | App name as input; **end-state-only items**; **per-app commit templates**; **"can't tell"**; **required quotes**; loose filename matching; checklists stored once and shared by all models; written spec |
| **6** Baselines | ✅ / 🟡 | Always-done, rules, plain question, generic verifier | Same "can't tell" option for the model baselines |
| **7** Metrics | 🟡 | Catch, false alarms, accuracy, F1, task-clustered bootstrap | **Coverage**, **McNemar**, **success criterion written down before the final run**; fix the bad-reply contradiction (the docstring says a bad reply counts as a flag; the code scores it as wrong) |
| **8** Main experiment | 🟡 | Claude results on all sets | Main result on **checkable screens**; per-app results; uncheckable cases reported separately |
| **9** Ablations | ❌ | — | Run v2 with each part removed: commit item, templates, quotes, process-item ban, "can't tell" |
| **10** Local model | ⚠️ | Backends, memory and speed logging | Run **9B** at full precision vs 4-bit on Set C (and B); NF4 instead of AWQ is acceptable if disclosed |
| **11** Error analysis | ❌ (raw data present) | The 22 + 8 Set C errors already listed, plus `errors.jsonl` | 30–50 errors coded by two people into types; recommendations for agent builders and app makers |
| **12** Deliverables (**Prof 3**) | ❌ | `all_results.html`, rebuild command | Talk with method and metrics up front; 4-page ACL report; clean public repo (no Chrome profile or private names, LICENSE, updated README, git) |

---

## 4. Plan from here (in order)

### Phase A: lock down what exists
- **A1. Run Part B** in VS Code: tests plus a rebuild from cache in a scratch copy. This confirms the baseline numbers are reproducible.
- **A2. Write the success criterion and the analysis plan into the repo before any new run.**
  - Example criterion: *"Checklist v2 beats the plain question on false-alarm rate at ≥ 95% catch rate on checkable Set C test screens, tested with McNemar."*
  - This is cheap, and it protects the result's credibility.
- **A3. Fix the documentation:** the stale README and team update, the wrong README claim 3, and the bad-reply docstring.

### Phase B: checkability (RQ1, Prof point 2)
- **B1. Annotation guide.** Annotators see only the task and the screen-reader text. Labels: done / not done / can't tell. Can't-tell reasons: depth cut-off, not the final screen, silent outcome, app exposes nothing.
- **B2. Two annotators label independently** (not Sai, since he built the data, and not an AI):
  - all **100 Set C screens**;
  - a **stratified Set B sample of about 100**, balanced by app and by done / not done.
- **B3. Compute kappa**, resolve disagreements, and freeze the checkable / uncheckable labels.
- **B4. Report the checkability rate** by set, by app and by reason.
- **Optional but strongest: record about 10–15 new tasks** as a fresh held-out Set C, recorded by a different team member on a different machine. This fixes both the "test set already seen" problem and the "one computer, one person" problem.

### Phase C: the method (Prof point 1)
- **C1. Write checklist v2** as a precise spec, following plan Step 5 (5a–5d).
- **C2. Implement it in Sai's code** (`checkers/llm.py`, `evaluate.py`):
  - a "can't tell" output for every model checker;
  - quote verification (the quote must appear in the screen text);
  - per-app commit templates;
  - stored checklists;
  - coverage and McNemar in the metrics;
  - switches for each ablation.
- **C3. Tune on dev only** (21 Set C dev screens plus dev tasks of the other sets). Look only at dev errors.

### Phase D: final runs, test split used once
- **D1. Run once on test:** checklist v2 plus all baselines with Claude, the ablations, and **9B full vs 4-bit**.
- **D2. Report on checkable screens** (main result), uncheckable screens (separately), per app and per set. Include coverage, intervals and McNemar.

### Phase E: analysis and writing
- **E1. Error taxonomy:** two people code 30–50 errors from v2 and the baselines.
- **E2. Recommendations** for agent builders (confirm the commit step before saying "Done") and app makers (expose save state).
- **E3. Talk:** problem → **method and metrics** → RQ1 → RQ2 → ablations → RQ3 → errors → limits.
- **E4. ACL report and public repo.**

---

## 5. Who does what

| Person | Owns |
|---|---|
| **Sai** | Part B support; v2 code changes (can't tell, quotes, templates, stored checklists, ablation switches, coverage, McNemar); 9B runs on the GPU; repo cleanup and README |
| **Fiza** | Checklist v2 spec and per-app templates; success criterion and analysis plan; dev-only tuning review; annotator #1; talk and report lead |
| **Simran** | Annotation guide; annotator #2; kappa and checkability tables; error taxonomy lead; optional fresh Set C recordings |
| **Shared** | Reading each other's sections, rehearsal, final review |

---

## 6. What to disclose honestly in the talk and report

- The public data has **no "agent said Done but skipped Save" cases**. Set C simulates the scenario with recorded before / cancelled / after screens.
- The test split was **run repeatedly while the data was being fixed**. The final v2 results are tuned on dev and run once. A fresh held-out set is included if it gets recorded.
- The first checklist (v1) **lost** to the plain question, and we explain why.
- The local model is **9B (or 2B) with NF4**, not AWQ.
- The audit annotators and the kappa value.
- **Set B measures checkability, not detection.**
