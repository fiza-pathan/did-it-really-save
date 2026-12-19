# Results (test_sets-a)

Each set is scored on its own; the sets are never pooled into one number, because they measure different things and Set A sessions also appear in Set B. Rates are percentages with bootstrap 95% intervals in brackets (whole tasks resampled). A flag means the checker said "not done". The row `baseline_always_done` never flags anything: a checker has to beat it.

## Set A: dataset screens just before and after the final click (sanity check: rules win by design; after merging identical screens, some after screens have no before screen)

24 examples (8 not done, 16 done) from 6 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 66.7% [53.8, 76.0] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 68.8% [24.9, 100.0] | 54.2% [35.0, 80.8] | 59.3% [51.9, 75.0] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 33.3% [24.0, 46.2] | 50.0% [38.7, 63.2] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 33.3% [24.0, 46.2] | 50.0% [38.7, 63.2] | 0 |

## Speed and memory

Seconds per example are model generation time over every example (both model calls for the checklist); for rules they are the measured run time. Peak memory is the largest peak over the recorded runs of that model. Inputs cut = screen texts longer than the limit, shortened before reaching the model.

| Checker | Model | Median s / example | Mean s / example | Peak RAM (MB) | Peak GPU (MB) | Inputs cut |
|---|---|---|---|---|---|---|
| simple_prompt | claude | 1.859 | 2.250 | 98 | n/a | 0 of 24 |
| generic_verifier | claude | 1.959 | 1.877 | 98 | n/a | 0 of 24 |
| checklist | claude | 4.627 | 4.392 | 98 | n/a | 0 of 24 |

## Can the outcome be read from the text at all?

- Set C cancelled recordings left out of the data because their text was identical to the completed screen: 1.
- Set B: leaving out the blanket labels, in 0 of 0 sessions the last snapshot was taken at most 30 s before the session ended. In the rest, whatever happened at the end is not in the text. Even near the end, many outcomes (a saved file, a changed setting) are not visible in the final screen.
- Set B (dev and test together): 62 examples share both their task and their exact final screen text with an example of the opposite label, so no text-only checker can get all of them right.
- Duplicates (dev and test together): examples with the same task and the same final screen were merged within each set (Set A: 20 merged, Set B: 150 merged); copies with different labels were all kept.
- Hand audit of Set C's cancelled screens (data/annotations/checkability_audit.csv), reading only that screen's text: the task being unfinished was visible in 22 of 29, not visible in 2, unclear in 5.
- An earlier version reported that 99.4% of before/after pairs differ in their text. A difference in text does not show that the outcome is visible (the two snapshots are often of different windows), so that number is no longer used.

## What each set contains

- Set C: before / after / cancelled recordings made for this project with full trees (values and states included). Personal folder and file names are replaced.
- Set B: the data file holds every snapshot of a real session in time order, but every checker is given only the last snapshot (with its header line naming the app or web page). The label is the dataset's success field (self-reported by people; checked by hand or marked failed for AI agents).
- Set A: pairs from the public dataset around the last Save/OK click. They were chosen because a confirm button is visible before and gone after, which is exactly what the rules checker looks for, so Set A is a sanity check that rules win by design, not a fair comparison. Many sessions had the identical before screen (the same Save As dialog), so after merging identical screens some after screens have no before screen and Set A is no longer half done, half not done.
