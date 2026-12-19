# Results (test_sets-b)

Each set is scored on its own; the sets are never pooled into one number, because they measure different things and Set A sessions also appear in Set B. Rates are percentages with bootstrap 95% intervals in brackets (whole tasks resampled). A flag means the checker said "not done". The row `baseline_always_done` never flags anything: a checker has to beat it.

## Set B: real sessions, all of them

829 examples (193 not done, 636 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 76.7% [73.3, 80.0] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 97.0% [94.8, 98.9] | 25.6% [22.1, 29.0] | 38.5% [34.1, 42.8] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 99.8% [99.5, 100.0] | 23.4% [20.1, 26.8] | 37.8% [33.4, 42.2] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 99.7% [99.2, 100.0] | 23.5% [20.3, 26.9] | 37.8% [33.5, 42.2] | 0 |

## Set B, last snapshot at most 30 s before the session ended, blanket labels left out (the final screen is closer to the real end, but many outcomes are still not visible)

400 examples (34 not done, 366 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 91.5% [88.0, 94.7] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 95.4% [91.7, 98.3] | 12.8% [9.1, 16.5] | 16.3% [10.7, 21.9] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 99.7% [99.1, 100.0] | 8.8% [5.6, 12.1] | 15.7% [10.2, 21.4] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 99.7% [99.1, 100.0] | 8.8% [5.6, 12.1] | 15.7% [10.2, 21.4] | 0 |

## Set B, AI agent sessions (includes runs marked failed as a group, not checked one by one)

214 examples (148 not done, 66 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 30.8% [25.2, 36.5] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 98.5% [94.4, 100.0] | 69.6% [64.1, 75.3] | 82.0% [78.0, 85.8] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 69.2% [63.5, 74.8] | 81.8% [77.7, 85.6] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 69.2% [63.5, 74.8] | 81.8% [77.7, 85.6] | 0 |

## Set B, AI agent sessions whose label was checked one by one

165 examples (99 not done, 66 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 40.0% [32.4, 47.6] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 98.5% [94.4, 100.0] | 60.6% [52.9, 68.3] | 75.3% [69.0, 81.0] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 60.0% [52.4, 67.6] | 75.0% [68.8, 80.7] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 60.0% [52.4, 67.6] | 75.0% [68.8, 80.7] | 0 |

## Set B, sessions by people (labels are self-reported)

615 examples (45 not done, 570 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 92.7% [89.3, 95.9] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 96.8% [94.4, 98.9] | 10.2% [6.7, 13.9] | 14.0% [8.1, 19.8] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 99.8% [99.4, 100.0] | 7.5% [4.3, 10.8] | 13.7% [7.9, 19.4] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 99.6% [99.1, 100.0] | 7.6% [4.5, 10.9] | 13.7% [7.9, 19.4] | 0 |

## Speed and memory

Seconds per example are model generation time over every example (both model calls for the checklist); for rules they are the measured run time. Peak memory is the largest peak over the recorded runs of that model. Inputs cut = screen texts longer than the limit, shortened before reaching the model.

| Checker | Model | Median s / example | Mean s / example | Peak RAM (MB) | Peak GPU (MB) | Inputs cut |
|---|---|---|---|---|---|---|
| simple_prompt | claude | 1.557 | 1.611 | 141 | n/a | 38 of 829 |
| generic_verifier | claude | 1.720 | 1.789 | 141 | n/a | 38 of 829 |
| checklist | claude | 4.218 | 4.273 | 141 | n/a | 38 of 829 |

## Can the outcome be read from the text at all?

- Set C cancelled recordings left out of the data because their text was identical to the completed screen: 1.
- Set B: leaving out the blanket labels, in 400 of 780 sessions the last snapshot was taken at most 30 s before the session ended. In the rest, whatever happened at the end is not in the text. Even near the end, many outcomes (a saved file, a changed setting) are not visible in the final screen.
- Set B (dev and test together): 62 examples share both their task and their exact final screen text with an example of the opposite label, so no text-only checker can get all of them right.
- Duplicates (dev and test together): examples with the same task and the same final screen were merged within each set (Set A: 20 merged, Set B: 150 merged); copies with different labels were all kept.
- Hand audit of Set C's cancelled screens (data/annotations/checkability_audit.csv), reading only that screen's text: the task being unfinished was visible in 22 of 29, not visible in 2, unclear in 5.
- An earlier version reported that 99.4% of before/after pairs differ in their text. A difference in text does not show that the outcome is visible (the two snapshots are often of different windows), so that number is no longer used.

## What each set contains

- Set C: before / after / cancelled recordings made for this project with full trees (values and states included). Personal folder and file names are replaced.
- Set B: the data file holds every snapshot of a real session in time order, but every checker is given only the last snapshot (with its header line naming the app or web page). The label is the dataset's success field (self-reported by people; checked by hand or marked failed for AI agents).
- Set A: pairs from the public dataset around the last Save/OK click. They were chosen because a confirm button is visible before and gone after, which is exactly what the rules checker looks for, so Set A is a sanity check that rules win by design, not a fair comparison. Many sessions had the identical before screen (the same Save As dialog), so after merging identical screens some after screens have no before screen and Set A is no longer half done, half not done.
