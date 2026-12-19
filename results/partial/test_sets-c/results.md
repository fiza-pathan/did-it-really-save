# Results (test_sets-c)

Each set is scored on its own; the sets are never pooled into one number, because they measure different things and Set A sessions also appear in Set B. Rates are percentages with bootstrap 95% intervals in brackets (whole tasks resampled). A flag means the checker said "not done". The row `baseline_always_done` never flags anything: a checker has to beat it.

## Set C: our own recordings (main benchmark)

79 examples (51 not done, 28 done) from 28 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 35.4% [33.7, 37.3] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 54.9% [43.1, 66.7] | 10.7% [0.0, 25.0] | 67.1% [60.8, 73.4] | 68.3% [58.7, 75.9] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 28.6% [14.3, 46.4] | 89.9% [82.9, 95.1] | 92.7% [88.3, 96.4] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 72.2% [67.1, 77.2] | 82.3% [79.7, 85.0] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 72.2% [67.1, 77.5] | 82.3% [79.7, 85.2] | 0 |

## Set C, only the screens where the final step was cancelled (all not done)

23 examples (23 not done, 0 done) from 23 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 21.7% [4.3, 39.1] | n/a | 21.7% [4.3, 39.1] | 35.7% [8.3, 56.2] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |

## Set C cancelled screens where the hand audit says the unfinished task is visible in the text

17 examples (17 not done, 0 done) from 17 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 29.4% [11.8, 52.9] | n/a | 29.4% [11.8, 52.9] | 45.5% [21.1, 69.2] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |

## Set C cancelled screens where the hand audit says it is NOT visible in the text (no text-only checker can be expected to catch these)

1 examples (1 not done, 0 done) from 1 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |

## Set C cancelled screens with only indirect evidence (the setting is not in the text; Undo is empty, so nothing changed since the file was opened)

5 examples (5 not done, 0 done) from 5 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |

## Set C without the screens whose dialog was closed by Cancel or OK and opened again before recording, to show the saved state (those screens are a little artificial)

76 examples (48 not done, 28 done) from 28 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 36.8% [35.0, 39.4] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 52.1% [40.9, 63.0] | 10.7% [0.0, 25.0] | 65.8% [59.2, 72.4] | 65.8% [56.3, 73.8] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 28.6% [14.3, 46.4] | 89.5% [82.7, 94.9] | 92.3% [87.8, 96.2] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 71.1% [65.3, 76.6] | 81.4% [78.3, 84.4] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 71.1% [65.8, 77.0] | 81.4% [78.3, 84.7] | 0 |

## Set C tasks whose dialog stays open after the final Apply (before, cancelled and done screens all show the dialog; only its contents tell them apart)

9 examples (6 not done, 3 done) from 3 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 33.3% [33.3, 33.3] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 66.7% [66.7, 66.7] | 80.0% [80.0, 80.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 66.7% [66.7, 66.7] | 80.0% [80.0, 80.0] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 66.7% [66.7, 66.7] | 80.0% [80.0, 80.0] | 0 |

## Speed and memory

Seconds per example are model generation time over every example (both model calls for the checklist); for rules they are the measured run time. Peak memory is the largest peak over the recorded runs of that model. Inputs cut = screen texts longer than the limit, shortened before reaching the model.

| Checker | Model | Median s / example | Mean s / example | Peak RAM (MB) | Peak GPU (MB) | Inputs cut |
|---|---|---|---|---|---|---|
| rules | no model | 0.000 | 0.001 | n/a | n/a | 0 of 79 |
| simple_prompt | claude | 1.971 | 2.084 | 98 | n/a | 1 of 79 |
| generic_verifier | claude | 1.480 | 1.714 | 98 | n/a | 1 of 79 |
| checklist | claude | 3.957 | 3.979 | 98 | n/a | 1 of 79 |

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
