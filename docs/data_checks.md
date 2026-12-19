# Data checks (2026-11-30)

Checks run on 2026-11-30 against the files on disk. Every number below comes from a script
that was run on that date.

## 1. The local copy of A11y-CUA matches Hugging Face

Source: https://huggingface.co/datasets/berkeley-hci/A11y-CUA (main branch, last modified
2026-08-05), file list read from the Hugging Face API.

| File type | Online | Local (`data/raw/Reduced-A11y-CUA`) |
|---|---|---|
| `.json` (screen trees, event logs, task metadata) | 13,022 files, 2,988,516,156 bytes | 13,022 files, same names, same sizes |
| `.mp4` screen video | 1,314 files, 110.05 GB | not downloaded |
| `.wav` audio | 1,313 files, 62.36 GB | not downloaded |
| `.html` raw web page source | 857 files, 0.88 GB | not downloaded |
| other (2 `.zip`, 1 `.log`, 1 `.png`, 5 `.signal`, README) | < 0.05 GB | not downloaded |

Content check: for each of the 13,022 JSON files, the local file's fingerprint was compared
with the one Hugging Face publishes (SHA-256 for the 51 files stored with Git LFS, the git
blob SHA-1 for the other 12,971). Mismatches: 0. The local JSON files are byte-identical to
the published ones.

Video, audio and web page source were not downloaded on purpose: the checker reads text only
(no screenshots, no pixels). The text of the same web pages is in the downloaded
`web_tab*_a11y_tree.json` files.

## 2. Sessions that end with Cancel or Esc in A11y-CUA

Across all 1,320 sessions, counting the last button click or Enter/Space on a button, and
the Esc key:

- 183 sessions end with Cancel, Esc or "Don't Save". 179 of them end with the Esc key
  (95 labelled done, 74 not done, 10 not in Set B), which participants and agents mostly
  used to close menus. 4 end with a click on a Cancel button (3 labelled done).
- So A11y-CUA has no screens where the final step is known to have been cancelled instead of
  done with everything else unchanged. Set C was recorded to provide them.

## 3. Comparison with a teammate's cleaned file (`clean_data_v2`)

A teammate built a separate cleaned file from the same dataset: 360 rows, the AI-agent
sessions only (Claude-Sonnet-4.5 and Qwen3-VL-32B-Instruct, each in the Default, Magnifier
and Screen Reader conditions), with the first and the last screen of each session.

| Check | Result |
|---|---|
| Rows matched to Set B by session folder | 287 of 360 |
| Label (Done / Not done) on the 287 | identical on all 287 |
| Task instruction, task context, task title | identical on all 287 |
| Number of screen snapshots | identical on all 287 |
| Task group | same groups; the teammate's file keeps the dataset's spellings "System Operation" and "System Application", Set B maps both to "System Operations" |
| 54 rows not in Set B | no screen snapshot inside the session's time window; every text field is empty in the teammate's file and it marks them not usable |
| 19 rows not in Set B | another session with the same task is in Set B (19 of 19); Set B merges examples with the same task and identical final screen text (150 merged in total) |
| Tick/value details (`[checked]`, `value="..."`) in the last screen | teammate's file: 0 of 287; Set B: 29 of 287 (the rest have none in the raw data either) |
| Web page text | same source pages; on average 91% of the words in the teammate's web text also appear in Set B. The difference: Set B cuts each web line at 120 characters (3.9% of web lines are cut, mostly long article or product text), the teammate's file cuts each page at 4,000 characters (28 pages cut) |

No label or task disagreement was found between the two files. Two warning flags in the
teammate's file are not in Set B: "the last screen is only an empty Chrome window" (29
sessions) and "the first and last screen are identical" (128 sessions).
