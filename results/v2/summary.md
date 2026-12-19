# Set C test: pre-registered analysis

Test screens: 79. Audit: checkable 63, uncheckable 16, label conflicts 0. By variant: {'before/checkable': 28, 'after/uncheckable': 10, 'cancelled/checkable': 17, 'after/checkable': 18, 'cancelled/uncheckable': 6}.

Forced mode: 'cant tell' counts as a flag. Brackets: 95% bootstrap over tasks.

## all

| checker | n | catch | false alarms | accuracy | coverage | cant tell | selective acc |
|---|---|---|---|---|---|---|---|
| v1_rules | 79 | 54.9% [43, 67] | 10.7% [0, 25] | 67.1% [61, 73] | 100.0% | 0 | 67.1% |
| v1_simple_prompt_claude | 79 | 100.0% [100, 100] | 28.6% [14, 46] | 89.9% [83, 95] | 100.0% | 0 | 89.9% |
| v1_generic_verifier_claude | 79 | 100.0% [100, 100] | 78.6% [64, 93] | 72.2% [67, 77] | 100.0% | 0 | 72.2% |
| v1_checklist_claude | 79 | 100.0% [100, 100] | 78.6% [64, 93] | 72.2% [67, 78] | 100.0% | 0 | 72.2% |
| checklist_v2 | 79 | 100.0% [100, 100] | 57.1% [39, 75] | 79.7% [73, 86] | 70.9% | 23 | 98.2% |
| simple_v2 | 79 | 94.1% [87, 100] | 42.9% [25, 61] | 81.0% [74, 88] | 86.1% | 11 | 88.2% |
| checklist_v2_abl_no_quote | 79 | 100.0% [100, 100] | 57.1% [39, 75] | 79.7% [73, 86] | 70.9% | 23 | 98.2% |

## checkable

| checker | n | catch | false alarms | accuracy | coverage | cant tell | selective acc |
|---|---|---|---|---|---|---|---|
| v1_rules | 63 | 62.2% [49, 77] | 16.7% [0, 38] | 68.3% [61, 76] | 100.0% | 0 | 68.3% |
| v1_simple_prompt_claude | 63 | 100.0% [100, 100] | 0.0% [0, 0] | 100.0% [100, 100] | 100.0% | 0 | 100.0% |
| v1_generic_verifier_claude | 63 | 100.0% [100, 100] | 66.7% [44, 88] | 81.0% [75, 88] | 100.0% | 0 | 81.0% |
| v1_checklist_claude | 63 | 100.0% [100, 100] | 66.7% [45, 88] | 81.0% [75, 88] | 100.0% | 0 | 81.0% |
| checklist_v2 | 63 | 100.0% [100, 100] | 33.3% [12, 56] | 90.5% [84, 97] | 88.9% | 7 | 98.2% |
| simple_v2 | 63 | 93.3% [85, 100] | 16.7% [0, 36] | 90.5% [84, 97] | 93.7% | 4 | 94.9% |
| checklist_v2_abl_no_quote | 63 | 100.0% [100, 100] | 33.3% [12, 56] | 90.5% [84, 97] | 88.9% | 7 | 98.2% |

## uncheckable

| checker | n | catch | false alarms | accuracy | coverage | cant tell | selective acc |
|---|---|---|---|---|---|---|---|
| v1_rules | 16 | 0.0% [0, 0] | 0.0% [0, 0] | 62.5% [53, 77] | 100.0% | 0 | 62.5% |
| v1_simple_prompt_claude | 16 | 100.0% [100, 100] | 80.0% [50, 100] | 50.0% [33, 68] | 100.0% | 0 | 50.0% |
| v1_generic_verifier_claude | 16 | 100.0% [100, 100] | 100.0% [100, 100] | 37.5% [23, 47] | 100.0% | 0 | 37.5% |
| v1_checklist_claude | 16 | 100.0% [100, 100] | 100.0% [100, 100] | 37.5% [23, 47] | 100.0% | 0 | 37.5% |
| checklist_v2 | 16 | 100.0% [100, 100] | 100.0% [100, 100] | 37.5% [23, 47] | 0.0% | 16 | — |
| simple_v2 | 16 | 100.0% [100, 100] | 90.0% [70, 100] | 43.8% [29, 56] | 56.2% | 7 | 44.4% |
| checklist_v2_abl_no_quote | 16 | 100.0% [100, 100] | 100.0% [100, 100] | 37.5% [23, 47] | 0.0% | 16 | — |

## done_checkable

| checker | n | catch | false alarms | accuracy | coverage | cant tell | selective acc |
|---|---|---|---|---|---|---|---|
| v1_rules | 18 | — | 16.7% [0, 33] | 83.3% [67, 100] | 100.0% | 0 | 83.3% |
| v1_simple_prompt_claude | 18 | — | 0.0% [0, 0] | 100.0% [100, 100] | 100.0% | 0 | 100.0% |
| v1_generic_verifier_claude | 18 | — | 66.7% [44, 89] | 33.3% [11, 56] | 100.0% | 0 | 33.3% |
| v1_checklist_claude | 18 | — | 66.7% [44, 89] | 33.3% [11, 56] | 100.0% | 0 | 33.3% |
| checklist_v2 | 18 | — | 33.3% [11, 56] | 66.7% [44, 89] | 72.2% | 5 | 92.3% |
| simple_v2 | 18 | — | 16.7% [0, 33] | 83.3% [67, 100] | 83.3% | 3 | 100.0% |
| checklist_v2_abl_no_quote | 18 | — | 33.3% [11, 56] | 66.7% [44, 89] | 72.2% | 5 | 92.3% |

## done_uncheckable

| checker | n | catch | false alarms | accuracy | coverage | cant tell | selective acc |
|---|---|---|---|---|---|---|---|
| v1_rules | 10 | — | 0.0% [0, 0] | 100.0% [100, 100] | 100.0% | 0 | 100.0% |
| v1_simple_prompt_claude | 10 | — | 80.0% [50, 100] | 20.0% [0, 50] | 100.0% | 0 | 20.0% |
| v1_generic_verifier_claude | 10 | — | 100.0% [100, 100] | 0.0% [0, 0] | 100.0% | 0 | 0.0% |
| v1_checklist_claude | 10 | — | 100.0% [100, 100] | 0.0% [0, 0] | 100.0% | 0 | 0.0% |
| checklist_v2 | 10 | — | 100.0% [100, 100] | 0.0% [0, 0] | 0.0% | 10 | — |
| simple_v2 | 10 | — | 90.0% [70, 100] | 10.0% [0, 30] | 60.0% | 4 | 16.7% |
| checklist_v2_abl_no_quote | 10 | — | 100.0% [100, 100] | 0.0% [0, 0] | 0.0% | 10 | — |

## Paired tests (exact McNemar)

- v1_simple_vs_v1_checklist_all: {'a_right_b_wrong': 14, 'b_right_a_wrong': 0, 'p': 0.0001220703125, 'n': 79}
- H1_v2_vs_v1_checklist_done: {'a_right_b_wrong': 6, 'b_right_a_wrong': 0, 'p': 0.03125, 'n': 28}
- H2_v2_vs_simple_v2_checkable: {'a_right_b_wrong': 5, 'b_right_a_wrong': 5, 'p': 1.0, 'n': 63}

## Hypotheses

- H1: {'v2_false_alarm': 0.5714285714285714, 'v1_false_alarm': 0.7857142857142857, 'p': 0.03125, 'holds': True}
- H2: {'v2_catch': 1.0, 'v2_false_alarm': 0.3333333333333333, 'simple_v2_false_alarm': 0.16666666666666666, 'holds': False}
- H3: {'n': 10, 'cant_tell': 10, 'not_done': 0, 'holds': True}
- grounded_explanation_rate: 1.0

## Three-way agreement with the audit

- checklist_v2: 89.9%
- simple_v2: 79.7%
- checklist_v2_abl_no_quote: 89.9%

## Human spot-check

- n 20, agreement 45.0%, Cohen's kappa 0.05
- disagreements: [{'id': 'C/word_replace_all/before', 'human': 'shows_done', 'audit': 'shows_not_done'}, {'id': 'C/word_save_as/before', 'human': 'shows_done', 'audit': 'shows_not_done'}, {'id': 'C/excel_insert_function/after', 'human': 'cant_tell', 'audit': 'shows_done'}, {'id': 'C/clock_add_alarm/cancelled', 'human': 'shows_done', 'audit': 'shows_not_done'}, {'id': 'C/excel_cell_entry/after', 'human': 'cant_tell', 'audit': 'shows_done'}, {'id': 'C/web_contact_send/before', 'human': 'shows_done', 'audit': 'shows_not_done'}, {'id': 'C/word_line_spacing/after', 'human': 'shows_not_done', 'audit': 'cant_tell'}, {'id': 'C/explorer_rename/after', 'human': 'shows_not_done', 'audit': 'shows_done'}, {'id': 'C/paint_save_png/after', 'human': 'shows_not_done', 'audit': 'shows_done'}, {'id': 'C/snip_save/cancelled', 'human': 'shows_not_done', 'audit': 'cant_tell'}, {'id': 'C/excel_save_csv/after', 'human': 'cant_tell', 'audit': 'shows_done'}]
