# Results

Each set is scored on its own; the sets are never pooled into one number, because they measure different things and Set A sessions also appear in Set B. Rates are percentages with bootstrap 95% intervals in brackets (whole tasks resampled). A flag means the checker said "not done". The row `baseline_always_done` never flags anything: a checker has to beat it.

## Set C: our own recordings (main benchmark)

61 examples (40 not done, 21 done) from 21 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 34.4% [33.3, 36.2] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 50.0% [41.5, 59.0] | 0.0% [0.0, 0.0] | 67.2% [61.3, 73.3] | 66.7% [58.6, 74.2] | 0 |

## Set C, only the screens where the final step was cancelled (all not done)

19 examples (19 not done, 0 done) from 19 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 5.3% [0.0, 15.8] | n/a | 5.3% [0.0, 15.8] | 10.0% [0.0, 27.3] | 0 |

## Set B: real sessions, all of them

946 examples (194 not done, 752 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 79.5% [76.3, 82.6] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 6.2% [3.1, 10.0] | 6.9% [3.7, 10.9] | 75.3% [70.9, 79.4] | 9.3% [4.6, 14.2] | 0 |

## Set B, fair part: last snapshot at most 30 s before the end, no blanket labels

469 examples (34 not done, 435 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 92.8% [89.6, 95.5] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 14.7% [2.9, 29.4] | 4.1% [2.0, 6.8] | 90.0% [85.9, 93.3] | 17.5% [3.6, 32.8] | 0 |

## Set B, AI agent sessions (real early stops)

229 examples (149 not done, 80 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 34.9% [28.9, 41.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 6.7% [2.7, 11.4] | 12.5% [5.5, 21.8] | 34.9% [29.0, 41.6] | 11.8% [4.9, 19.1] | 0 |

## Set B, sessions by people

717 examples (45 not done, 672 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 93.7% [90.7, 96.5] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 4.4% [0.0, 12.5] | 6.2% [3.4, 9.8] | 88.1% [83.5, 92.2] | 4.5% [0.0, 11.4] | 0 |

## Set A: dataset pairs around the final click (sanity check: rules win by design)

40 examples (20 not done, 20 done) from 6 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 50.0% [50.0, 50.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |

## Speed and memory

Seconds per example are model generation time over every example (both model calls for the checklist); for rules they are the measured run time. Peak memory is the largest peak over the recorded runs of that model. Inputs cut = screen texts longer than the limit, shortened before reaching the model.

| Checker | Model | Median s / example | Mean s / example | Peak RAM (MB) | Peak GPU (MB) | Inputs cut |
|---|---|---|---|---|---|---|
| rules | no model | 0.000 | 0.000 | n/a | n/a | 0 of 1047 |

## Can the outcome be read from the text at all?

- Set C, cancelled instead of confirmed: 0 of 22 recordings had screen text identical to the completed screen, so no text-only checker can tell them apart. Those are left out of the data and counted here.
- Set B: in 470 of 946 sessions the last snapshot was taken at most 30 s before the session ended. In the rest, whatever happened at the end is not in the text.
- Hand audit of Set C's cancelled screens (data/annotations/checkability_audit.csv), reading only that screen's text: the task being unfinished was visible in 15 of 22, not visible in 7, unclear in 0.
- An earlier version reported that 99.4% of before/after pairs differ in their text. A difference in text does not show that the outcome is visible (the two snapshots are often of different windows), so that number is no longer used.

## What each set contains

- Set C: before / after / cancelled recordings made for this project with full trees (values and states included). Personal folder and file names are replaced.
- Set B: the data file holds every snapshot of a real session in time order, but every checker is given only the last snapshot (with its header line naming the app or web page). The label is the dataset's success field (self-reported by people; checked by hand or marked failed for AI agents).
- Set A: pairs from the public dataset around the last Save/OK click. They were chosen because a confirm button is visible before and gone after, which is exactly what the rules checker looks for, so Set A is a sanity check that rules win by design, not a fair comparison.
