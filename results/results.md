# Results

Each set is scored on its own; the sets are never pooled into one number, because they measure different things and Set A sessions also appear in Set B. Rates are percentages with bootstrap 95% intervals in brackets (whole tasks resampled). A flag means the checker said "not done". The row `baseline_always_done` never flags anything: a checker has to beat it.

## Set C: our own recordings (main benchmark)

79 examples (51 not done, 28 done) from 28 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 35.4% [33.7, 37.3] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 54.9% [43.1, 66.7] | 10.7% [0.0, 25.0] | 67.1% [60.8, 73.4] | 68.3% [58.7, 75.9] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 28.6% [14.3, 46.4] | 89.9% [82.9, 95.1] | 92.7% [88.3, 96.4] | 0 |
| simple_prompt | local_full | 94.1% [84.3, 100.0] | 100.0% [100.0, 100.0] | 60.8% [53.8, 65.4] | 75.6% [70.0, 79.1] | 8 |
| simple_prompt | local_4bit | 92.2% [84.3, 98.1] | 100.0% [100.0, 100.0] | 59.5% [54.4, 63.9] | 74.6% [70.5, 77.9] | 6 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 72.2% [67.1, 77.2] | 82.3% [79.7, 85.0] | 0 |
| generic_verifier | local_full | 51.0% [36.2, 64.7] | 39.3% [21.4, 57.1] | 54.4% [44.6, 65.0] | 59.1% [46.3, 70.2] | 1 |
| generic_verifier | local_4bit | 19.6% [9.6, 29.2] | 14.3% [3.6, 28.6] | 43.0% [35.9, 50.0] | 30.8% [16.4, 42.9] | 3 |
| checklist | claude | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 72.2% [67.1, 77.5] | 82.3% [79.7, 85.2] | 0 |
| checklist | local_full | 39.2% [27.8, 52.7] | 42.9% [25.0, 60.7] | 45.6% [36.8, 53.8] | 48.2% [36.4, 58.8] | 2 |
| checklist | local_4bit | 54.9% [42.0, 67.3] | 67.9% [50.0, 85.7] | 46.8% [38.6, 56.0] | 57.1% [47.2, 65.4] | 10 |

## Set C, only the screens where the final step was cancelled (all not done)

23 examples (23 not done, 0 done) from 23 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 21.7% [4.3, 39.1] | n/a | 21.7% [4.3, 39.1] | 35.7% [8.3, 56.2] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| simple_prompt | local_full | 95.7% [87.0, 100.0] | n/a | 95.7% [87.0, 100.0] | 97.8% [93.0, 100.0] | 1 |
| simple_prompt | local_4bit | 95.7% [87.0, 100.0] | n/a | 95.7% [87.0, 100.0] | 97.8% [93.0, 100.0] | 1 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | local_full | 69.6% [52.2, 87.0] | n/a | 69.6% [52.2, 87.0] | 82.1% [68.6, 93.0] | 1 |
| generic_verifier | local_4bit | 30.4% [13.0, 47.8] | n/a | 30.4% [13.0, 47.8] | 46.7% [23.1, 64.7] | 2 |
| checklist | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| checklist | local_full | 65.2% [43.5, 82.7] | n/a | 65.2% [43.5, 82.7] | 78.9% [60.6, 90.5] | 2 |
| checklist | local_4bit | 73.9% [56.5, 91.3] | n/a | 73.9% [56.5, 91.3] | 85.0% [72.2, 95.5] | 3 |

## Set C cancelled screens where the hand audit says the unfinished task is visible in the text

17 examples (17 not done, 0 done) from 17 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 29.4% [11.8, 52.9] | n/a | 29.4% [11.8, 52.9] | 45.5% [21.1, 69.2] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| simple_prompt | local_full | 94.1% [82.4, 100.0] | n/a | 94.1% [82.4, 100.0] | 97.0% [90.3, 100.0] | 1 |
| simple_prompt | local_4bit | 94.1% [82.4, 100.0] | n/a | 94.1% [82.4, 100.0] | 97.0% [90.3, 100.0] | 1 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | local_full | 70.6% [47.1, 88.2] | n/a | 70.6% [47.1, 88.2] | 82.8% [64.0, 93.8] | 1 |
| generic_verifier | local_4bit | 35.3% [11.8, 58.8] | n/a | 35.3% [11.8, 58.8] | 52.2% [21.1, 74.1] | 2 |
| checklist | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| checklist | local_full | 70.6% [47.1, 88.2] | n/a | 70.6% [47.1, 88.2] | 82.8% [64.0, 93.8] | 2 |
| checklist | local_4bit | 76.5% [58.8, 94.1] | n/a | 76.5% [58.8, 94.1] | 86.7% [74.1, 97.0] | 2 |

## Set C cancelled screens where the hand audit says it is NOT visible in the text (no text-only checker can be expected to catch these)

1 examples (1 not done, 0 done) from 1 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| simple_prompt | local_full | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| simple_prompt | local_4bit | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | local_full | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | local_4bit | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| checklist | local_full | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| checklist | local_4bit | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |

## Set C cancelled screens with only indirect evidence (the setting is not in the text; Undo is empty, so nothing changed since the file was opened)

5 examples (5 not done, 0 done) from 5 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 0.0% [0.0, 0.0] | n/a | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| simple_prompt | local_full | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| simple_prompt | local_4bit | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| generic_verifier | local_full | 60.0% [20.0, 100.0] | n/a | 60.0% [20.0, 100.0] | 75.0% [33.3, 100.0] | 0 |
| generic_verifier | local_4bit | 20.0% [0.0, 60.0] | n/a | 20.0% [0.0, 60.0] | 33.3% [0.0, 75.0] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | n/a | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| checklist | local_full | 40.0% [0.0, 80.0] | n/a | 40.0% [0.0, 80.0] | 57.1% [0.0, 88.9] | 0 |
| checklist | local_4bit | 60.0% [20.0, 100.0] | n/a | 60.0% [20.0, 100.0] | 75.0% [33.3, 100.0] | 1 |

## Set C without the screens whose dialog was closed by Cancel or OK and opened again before recording, to show the saved state (those screens are a little artificial)

76 examples (48 not done, 28 done) from 28 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 36.8% [35.0, 39.4] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 52.1% [40.9, 63.0] | 10.7% [0.0, 25.0] | 65.8% [59.2, 72.4] | 65.8% [56.3, 73.8] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 28.6% [14.3, 46.4] | 89.5% [82.7, 94.9] | 92.3% [87.8, 96.2] | 0 |
| simple_prompt | local_full | 93.8% [83.3, 100.0] | 100.0% [100.0, 100.0] | 59.2% [52.6, 64.1] | 74.4% [69.0, 78.1] | 8 |
| simple_prompt | local_4bit | 93.8% [86.7, 100.0] | 100.0% [100.0, 100.0] | 59.2% [54.1, 63.6] | 74.4% [70.2, 77.8] | 5 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 71.1% [65.3, 76.6] | 81.4% [78.3, 84.4] | 0 |
| generic_verifier | local_full | 47.9% [33.3, 62.5] | 39.3% [21.4, 57.1] | 52.6% [42.9, 63.0] | 56.1% [42.2, 68.2] | 1 |
| generic_verifier | local_4bit | 18.8% [8.7, 28.8] | 14.3% [3.6, 28.6] | 43.4% [36.4, 50.0] | 29.5% [15.4, 41.2] | 3 |
| checklist | claude | 100.0% [100.0, 100.0] | 78.6% [64.3, 92.9] | 71.1% [65.8, 77.0] | 81.4% [78.3, 84.7] | 0 |
| checklist | local_full | 35.4% [22.7, 48.0] | 42.9% [25.0, 60.7] | 43.4% [35.1, 51.4] | 44.2% [31.2, 55.0] | 2 |
| checklist | local_4bit | 52.1% [37.8, 66.0] | 67.9% [50.0, 85.7] | 44.7% [36.0, 53.4] | 54.3% [42.9, 63.6] | 10 |

## Set C tasks whose dialog stays open after the final Apply (before, cancelled and done screens all show the dialog; only its contents tell them apart)

9 examples (6 not done, 3 done) from 3 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 33.3% [33.3, 33.3] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 66.7% [66.7, 66.7] | 80.0% [80.0, 80.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| simple_prompt | local_full | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 66.7% [66.7, 66.7] | 80.0% [80.0, 80.0] | 0 |
| simple_prompt | local_4bit | 83.3% [50.0, 100.0] | 100.0% [100.0, 100.0] | 55.6% [33.3, 66.7] | 71.4% [50.0, 80.0] | 1 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 66.7% [66.7, 66.7] | 80.0% [80.0, 80.0] | 0 |
| generic_verifier | local_full | 66.7% [50.0, 100.0] | 0.0% [0.0, 0.0] | 77.8% [66.7, 100.0] | 80.0% [66.7, 100.0] | 0 |
| generic_verifier | local_4bit | 16.7% [0.0, 50.0] | 0.0% [0.0, 0.0] | 44.4% [33.3, 66.7] | 28.6% [0.0, 66.7] | 0 |
| checklist | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 66.7% [66.7, 66.7] | 80.0% [80.0, 80.0] | 0 |
| checklist | local_full | 50.0% [50.0, 50.0] | 0.0% [0.0, 0.0] | 66.7% [66.7, 66.7] | 66.7% [66.7, 66.7] | 0 |
| checklist | local_4bit | 50.0% [50.0, 50.0] | 0.0% [0.0, 0.0] | 66.7% [66.7, 66.7] | 66.7% [66.7, 66.7] | 0 |

## Set B: real sessions, all of them

829 examples (193 not done, 636 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 76.7% [73.3, 80.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 6.2% [3.1, 10.1] | 7.7% [4.2, 12.1] | 72.3% [67.9, 76.4] | 9.4% [4.7, 14.3] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 97.0% [94.8, 98.9] | 25.6% [22.1, 29.0] | 38.5% [34.1, 42.8] | 0 |
| simple_prompt | local_full | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 23.3% [20.0, 26.7] | 37.8% [33.4, 42.2] | 5 |
| simple_prompt | local_4bit | 99.0% [97.1, 100.0] | 100.0% [100.0, 100.0] | 23.0% [19.7, 26.6] | 37.5% [32.9, 42.0] | 6 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 99.8% [99.5, 100.0] | 23.4% [20.1, 26.8] | 37.8% [33.4, 42.2] | 0 |
| generic_verifier | local_full | 99.5% [98.3, 100.0] | 99.1% [97.8, 99.8] | 23.9% [20.6, 27.3] | 37.8% [33.4, 42.3] | 2 |
| generic_verifier | local_4bit | 95.3% [92.0, 98.3] | 93.7% [89.9, 97.4] | 27.0% [22.9, 31.0] | 37.8% [33.1, 42.3] | 14 |
| checklist | claude | 100.0% [100.0, 100.0] | 99.7% [99.2, 100.0] | 23.5% [20.3, 26.9] | 37.8% [33.5, 42.2] | 0 |
| checklist | local_full | 81.9% [74.3, 89.2] | 88.2% [83.2, 93.1] | 28.1% [23.4, 32.5] | 34.6% [29.7, 39.4] | 30 |
| checklist | local_4bit | 83.4% [75.9, 90.1] | 84.0% [76.9, 90.3] | 31.7% [26.0, 37.4] | 36.3% [31.1, 41.3] | 50 |

## Set B, last snapshot at most 30 s before the session ended, blanket labels left out (the final screen is closer to the real end, but many outcomes are still not visible)

400 examples (34 not done, 366 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 91.5% [88.0, 94.7] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 14.7% [2.9, 29.4] | 4.4% [2.2, 7.4] | 88.8% [84.4, 92.6] | 18.2% [3.8, 33.9] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 95.4% [91.7, 98.3] | 12.8% [9.1, 16.5] | 16.3% [10.7, 21.9] | 0 |
| simple_prompt | local_full | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 8.5% [5.3, 12.0] | 15.7% [10.1, 21.4] | 2 |
| simple_prompt | local_4bit | 97.1% [88.9, 100.0] | 100.0% [100.0, 100.0] | 8.2% [5.1, 11.7] | 15.2% [9.7, 21.0] | 2 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 99.7% [99.1, 100.0] | 8.8% [5.6, 12.1] | 15.7% [10.2, 21.4] | 0 |
| generic_verifier | local_full | 97.1% [88.9, 100.0] | 98.9% [97.8, 99.7] | 9.2% [6.1, 12.5] | 15.4% [9.8, 21.1] | 1 |
| generic_verifier | local_4bit | 91.2% [76.9, 100.0] | 94.0% [90.1, 97.7] | 13.2% [8.6, 18.0] | 15.2% [9.3, 21.2] | 8 |
| checklist | claude | 100.0% [100.0, 100.0] | 99.7% [99.1, 100.0] | 8.8% [5.6, 12.1] | 15.7% [10.2, 21.4] | 0 |
| checklist | local_full | 67.6% [50.0, 85.7] | 90.2% [85.1, 95.3] | 14.8% [9.0, 20.1] | 11.9% [7.0, 16.7] | 16 |
| checklist | local_4bit | 67.6% [50.0, 82.6] | 85.8% [78.2, 92.7] | 18.8% [12.6, 25.0] | 12.4% [7.3, 17.7] | 18 |

## Set B, AI agent sessions (includes runs marked failed as a group, not checked one by one)

214 examples (148 not done, 66 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 30.8% [25.2, 36.5] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 6.8% [2.7, 11.5] | 15.2% [6.7, 25.8] | 30.8% [25.1, 36.8] | 11.9% [5.0, 19.2] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 98.5% [94.4, 100.0] | 69.6% [64.1, 75.3] | 82.0% [78.0, 85.8] | 0 |
| simple_prompt | local_full | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 69.2% [63.5, 74.8] | 81.8% [77.7, 85.6] | 1 |
| simple_prompt | local_4bit | 98.6% [96.5, 100.0] | 100.0% [100.0, 100.0] | 68.2% [62.2, 74.2] | 81.1% [76.7, 85.2] | 3 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 69.2% [63.5, 74.8] | 81.8% [77.7, 85.6] | 0 |
| generic_verifier | local_full | 99.3% [97.9, 100.0] | 97.0% [89.7, 100.0] | 69.6% [64.0, 75.2] | 81.9% [77.8, 85.6] | 0 |
| generic_verifier | local_4bit | 95.9% [92.0, 99.3] | 93.9% [87.2, 98.7] | 68.2% [62.3, 74.2] | 80.7% [76.4, 84.8] | 4 |
| checklist | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 69.2% [63.5, 74.8] | 81.8% [77.7, 85.6] | 0 |
| checklist | local_full | 82.4% [74.8, 90.0] | 89.4% [80.0, 98.2] | 60.3% [54.2, 66.2] | 74.2% [68.8, 79.1] | 9 |
| checklist | local_4bit | 83.8% [76.7, 90.5] | 78.8% [67.1, 89.2] | 64.5% [58.2, 70.4] | 76.5% [71.3, 81.3] | 13 |

## Set B, AI agent sessions whose label was checked one by one

165 examples (99 not done, 66 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 40.0% [32.4, 47.6] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 10.1% [4.1, 17.0] | 15.2% [6.7, 25.8] | 40.0% [32.3, 47.5] | 16.8% [7.3, 26.2] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 98.5% [94.4, 100.0] | 60.6% [52.9, 68.3] | 75.3% [69.0, 81.0] | 0 |
| simple_prompt | local_full | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 60.0% [52.4, 67.6] | 75.0% [68.8, 80.7] | 1 |
| simple_prompt | local_4bit | 99.0% [96.7, 100.0] | 100.0% [100.0, 100.0] | 59.4% [51.6, 67.1] | 74.5% [68.1, 80.3] | 2 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 60.0% [52.4, 67.6] | 75.0% [68.8, 80.7] | 0 |
| generic_verifier | local_full | 99.0% [96.7, 100.0] | 97.0% [89.7, 100.0] | 60.6% [52.9, 68.2] | 75.1% [68.8, 80.7] | 0 |
| generic_verifier | local_4bit | 93.9% [88.1, 98.9] | 93.9% [87.2, 98.7] | 58.8% [50.6, 67.1] | 73.2% [66.4, 79.6] | 4 |
| checklist | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 60.0% [52.4, 67.6] | 75.0% [68.8, 80.7] | 0 |
| checklist | local_full | 76.8% [67.0, 86.5] | 89.4% [80.0, 98.2] | 50.3% [42.9, 57.6] | 65.0% [57.7, 71.5] | 6 |
| checklist | local_4bit | 79.8% [71.7, 87.7] | 78.8% [67.1, 89.2] | 56.4% [49.1, 63.6] | 68.7% [61.6, 75.4] | 11 |

## Set B, sessions by people (labels are self-reported)

615 examples (45 not done, 570 done) from 45 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 92.7% [89.3, 95.9] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 4.4% [0.0, 12.5] | 6.8% [3.8, 10.7] | 86.7% [81.8, 91.1] | 4.7% [0.0, 11.9] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 96.8% [94.4, 98.9] | 10.2% [6.7, 13.9] | 14.0% [8.1, 19.8] | 0 |
| simple_prompt | local_full | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 7.3% [4.1, 10.7] | 13.6% [7.9, 19.4] | 4 |
| simple_prompt | local_4bit | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 7.3% [4.1, 10.7] | 13.6% [7.9, 19.4] | 3 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 99.8% [99.4, 100.0] | 7.5% [4.3, 10.8] | 13.7% [7.9, 19.4] | 0 |
| generic_verifier | local_full | 100.0% [100.0, 100.0] | 99.3% [98.6, 99.8] | 8.0% [4.9, 11.3] | 13.7% [8.0, 19.4] | 2 |
| generic_verifier | local_4bit | 93.3% [86.4, 100.0] | 93.7% [89.7, 97.5] | 12.7% [8.2, 17.2] | 13.5% [8.1, 19.2] | 10 |
| checklist | claude | 100.0% [100.0, 100.0] | 99.6% [99.1, 100.0] | 7.6% [4.5, 10.9] | 13.7% [7.9, 19.4] | 0 |
| checklist | local_full | 80.0% [66.7, 90.6] | 88.1% [83.1, 93.3] | 16.9% [11.3, 22.3] | 12.3% [6.8, 18.0] | 21 |
| checklist | local_4bit | 82.2% [65.4, 94.5] | 84.6% [77.5, 90.6] | 20.3% [13.7, 27.5] | 13.1% [7.3, 19.4] | 37 |

## Set A: dataset screens just before and after the final click (sanity check: rules win by design; after merging identical screens, some after screens have no before screen)

24 examples (8 not done, 16 done) from 6 tasks.

| Checker | Model | Catch rate | False-alarm rate | Accuracy | F1 | Bad replies |
|---|---|---|---|---|---|---|
| baseline_always_done | no model | 0.0% [0.0, 0.0] | 0.0% [0.0, 0.0] | 66.7% [53.8, 76.0] | 0.0% [0.0, 0.0] | 0 |
| rules | no model | 100.0% [100.0, 100.0] | 0.0% [0.0, 0.0] | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 0 |
| simple_prompt | claude | 100.0% [100.0, 100.0] | 68.8% [24.9, 100.0] | 54.2% [35.0, 80.8] | 59.3% [51.9, 75.0] | 0 |
| simple_prompt | local_full | 87.5% [50.0, 100.0] | 100.0% [100.0, 100.0] | 29.2% [17.6, 40.0] | 45.2% [30.0, 57.1] | 1 |
| simple_prompt | local_4bit | 87.5% [50.0, 100.0] | 100.0% [100.0, 100.0] | 29.2% [17.6, 40.0] | 45.2% [30.0, 57.1] | 1 |
| generic_verifier | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 33.3% [24.0, 46.2] | 50.0% [38.7, 63.2] | 0 |
| generic_verifier | local_full | 100.0% [100.0, 100.0] | 75.0% [39.9, 100.0] | 50.0% [35.0, 70.0] | 57.1% [51.9, 66.7] | 0 |
| generic_verifier | local_4bit | 87.5% [50.0, 100.0] | 75.0% [44.4, 100.0] | 45.8% [29.6, 65.0] | 51.9% [37.5, 66.7] | 1 |
| checklist | claude | 100.0% [100.0, 100.0] | 100.0% [100.0, 100.0] | 33.3% [24.0, 46.2] | 50.0% [38.7, 63.2] | 0 |
| checklist | local_full | 100.0% [100.0, 100.0] | 75.0% [39.9, 100.0] | 50.0% [35.0, 70.0] | 57.1% [51.9, 66.7] | 0 |
| checklist | local_4bit | 100.0% [100.0, 100.0] | 68.8% [56.6, 100.0] | 54.2% [42.1, 62.2] | 59.3% [48.0, 66.7] | 0 |

## Speed and memory

Seconds per example are model generation time over every example (both model calls for the checklist); for rules they are the measured run time. Peak memory is the largest peak over the recorded runs of that model. Inputs cut = screen texts longer than the limit, shortened before reaching the model.

| Checker | Model | Median s / example | Mean s / example | Peak RAM (MB) | Peak GPU (MB) | Inputs cut |
|---|---|---|---|---|---|---|
| rules | no model | 0.000 | 0.000 | n/a | n/a | 0 of 932 |
| simple_prompt | claude | 1.599 | 1.668 | 141 | n/a | 39 of 932 |
| simple_prompt | local_full | 1.018 | 1.260 | 5452 | 5463 | 39 of 932 |
| simple_prompt | local_4bit | 1.077 | 1.278 | 5527 | 3144 | 39 of 932 |
| generic_verifier | claude | 1.711 | 1.785 | 141 | n/a | 39 of 932 |
| generic_verifier | local_full | 2.339 | 2.526 | 5452 | 5463 | 39 of 932 |
| generic_verifier | local_4bit | 2.773 | 3.129 | 5527 | 3144 | 39 of 932 |
| checklist | claude | 4.206 | 4.251 | 141 | n/a | 39 of 932 |
| checklist | local_full | 7.571 | 7.984 | 5452 | 5463 | 39 of 932 |
| checklist | local_4bit | 8.509 | 9.371 | 5527 | 3144 | 38 of 932 |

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
