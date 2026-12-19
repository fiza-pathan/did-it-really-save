# What changed since your last review

Your earlier review found real problems. This is what was done about each one. Please check
these claims against the files instead of trusting this list.

| Your earlier point | What was done | Where to check |
|---|---|---|
| Set A is circular: rules win by design | Kept, but now reported only as a "sanity check", never as a fair comparison | 10_results (Set A heading and "What each set contains") |
| Set A pairs with unrelated or empty "after" windows | 11 of 38 pairs dropped with one written rule (before dialog not loaded; after shows neither the task's app nor its result; after still shows the confirm flow unfinished). 27 pairs remain | 08_set_a_review.csv (rows starting "second review (2026-11-26)"), 05_set_a_all |
| Set B is not "the final screen" | The data file still keeps every snapshot, but every checker is now given only the last snapshot (with its header line). Function `final_snapshot` | 13_evaluate.py, 07_set_b sample (field final_screen_given_to_checkers) |
| Set B's last snapshot is often long before the session ended | New "fair part" of Set B: last snapshot at most 30 s before the end, and no blanket labels. Reported separately | 13_evaluate.py (SLICES), 10_results |
| 67 blanket "unsuccessful" Qwen labels | Left out of the fair part of Set B | same |
| Pooled "all examples" headline is misleading | Removed. Every set is scored on its own. An "always says done" baseline row is in every table | 10_results |
| 30 Set A sessions also counted in Set B | No pooled number any more, so nothing is counted twice | 10_results |
| The 99.4% "checkable from text" number | Removed and replaced by a hand audit of the cancelled screens | 09 audit file, 10_results |
| Set C has almost no non-dialog "not done" cases | 22 new "cancelled" recordings: same set-up, but Cancel/Esc pressed instead of the final step (label not_done). Rules checker now catches 1 of 19 of these in the test split | 06_set_c parts (ids ending /cancelled), 04 task sheet (cancel_step) |
| notepad_replace_all "after" was unsaved | Task changed to "...and save the file"; re-recorded (before = replaced but unsaved, after = saved) | 06_set_c, 04 task sheet |
| Personal names in Set C | Scrubbing now runs inside the data build: every spelling of the owner's name becomes USER, non-standard File Explorer folders become "folder", files not named in the task become "file" | 12_scrub.py, 06_set_c parts |

Not changed (on purpose or not yet):
- 12 of 37 Set C tasks are still unrecorded (File Explorer, Windows settings, browser); they must be recorded by hand.
- Set C dev split is still small (4 tasks), because it was drawn from all 37 planned tasks.
- The language-model checkers have not been run on the fixed data yet; 10_results has the rules checker and the baseline only.
- Some cancelled screens differ from their "after" screens in ways unrelated to the outcome (clock countdown text, selected Paint tool, Excel title-bar label, scrollbars), because they were recorded on a different day. The checkers are zero-shot prompts and rules, not trained models.

## How many lines each data file has (please confirm you can see all of them)

| File | Lines (examples) |
|---|---|
| 05_set_a_all.jsonl.txt | 54 |
| 06_set_c_part1_of_7 to part7_of_7 | 12 + 6 + 11 + 17 + 8 + 9 + 9 = 72 |
| 07_set_b_test_sample40_final_screen_only.jsonl.txt | 40 |
| 08_set_a_review.csv.txt | 102 rows + header |
| 09_set_c_cancelled_checkability_audit.csv.txt | 22 rows + header |
