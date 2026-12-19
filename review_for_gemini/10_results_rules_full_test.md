# Results

1048 examples (245 not done, 803 done). Rates in percent with bootstrap 95% intervals in brackets (whole tasks resampled). A flag means the checker said "not done".

## All examples

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies | n |
|---|---|---|---|---|---|---|---|
| rules | none | 24.5% [14.5, 36.1] | 6.6% [3.6, 10.1] | 77.3% [73.3, 81.3] | 33.5% [21.1, 47.2] | 0 | 1048 |

## Constructed pairs vs real sessions

Constructed = Sets A and C (the screen just before and just after the final confirming step). Real = Set B (the last screen of whole sessions; its not-done cases are real early stops, split into AI agents and people).

| Checker | Model | Slice | n (not done / done) | Catch rate | False-alarm rate |
|---|---|---|---|---|---|
| rules | none | set_A | 30 / 30 | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] |
| rules | none | set_B | 194 / 752 | 6.2% [3.1, 10.0] | 6.9% [3.7, 10.9] |
| rules | none | set_C | 21 / 21 | 85.7% [71.4, 100.0] | 4.8% [0.0, 14.3] |
| rules | none | constructed | 51 / 51 | 94.1% [83.9, 100.0] | 2.0% [0.0, 7.5] |
| rules | none | real | 194 / 752 | 6.2% [3.1, 10.0] | 6.9% [3.7, 10.9] |
| rules | none | real_agent | 149 / 80 | 6.7% [2.7, 11.4] | 12.5% [5.5, 21.8] |
| rules | none | real_human | 45 / 672 | 4.4% [0.0, 12.5] | 6.2% [3.4, 9.8] |

## Speed and memory

Seconds per example are model generation time (both model calls for the checklist); for rules they are the measured run time. Peak memory is the largest peak over the recorded runs of that model.

| Checker | Model | Median s / example | Mean s / example | Peak RAM (MB) | Peak GPU (MB) | Inputs cut |
|---|---|---|---|---|---|---|
| rules | none | 0.000 | 0.000 | n/a | n/a | 0 |

## Checkable from text alone

- Set A pair search (docs/data_report.md, section 6): 135 of 136 before/after pairs differ in their text. Of the reviewed pairs, 0 more were dropped as identical.
- Set C recordings: 25 of 25 pairs differ.
- Together: 99.4%. Caveat from the data report: Set A pairs often differ because the two snapshots show different windows, not because the change itself is visible.
