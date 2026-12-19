# Phase 0 data report: A11y-CUA

Date of inspection: 2026-11-16.
Every number below was measured on the downloaded files by `scripts/inspect_data.py`
and is stored in `docs/data_report_numbers.json` (per-session detail in
`docs/data_report_sessions.jsonl`). Where a number comes from somewhere else
(the dataset card, the recorder's source code, a manual look) it says so.

## 1. Short answers to the five Phase 0 questions

| Question in the brief | Answer |
|---|---|
| 1. What is the real schema? | See section 3. One folder per session with a metadata file, per-app event logs, desktop tree snapshots, and per-tab web logs. |
| 2. How many sessions, tasks, snapshots? | 1,320 sessions, 60 tasks (22 sessions per task), 6,562 desktop tree snapshots and 857 web tree snapshots. Median 4 desktop snapshots per session. |
| 3. Are snapshots saved on a window switch or every ~15 s? | Half right. They are saved when a window gains focus. There is no 15-second timer. 15 s is a *cooldown*: the same window is not re-captured within 15 s. See section 5. |
| 4. How many sessions have a usable before/after pair around the final step? | Far fewer than the plan needs. 136 sessions have a snapshot on both sides of their last Save/OK/Apply/Send action; in 82 of them the confirm button is visible before and gone after; only 29 of those are Save dialogs. A manual look suggests well under half of the 136 are really the task's *final* step. See section 6. |
| 5. Written to `docs/data_report.md`? | This file. |

**Bottom line.** The dataset is real, complete and well labelled for task success, but it
was not recorded in a way that supports the Phase 1 plan as written. Three properties
get in the way:

1. Desktop trees carry **no states and no values** (no checked/unchecked, no typed text),
   and are cut off at depth 4.
2. Snapshots are **sparse and tied to window focus**, so the final screen of a session is
   usually not captured.
3. There is **no record of an agent saying "Done"** and no failure reason for agent runs,
   so "the agent stopped early but claimed success" cannot be read off the labels.

Section 8 gives a recommendation for how to proceed.

## 2. What was downloaded

- Source: `berkeley-hci/Reduced-A11y-CUA` on Hugging Face, commit
  `26ee1103f74436cb7051543ba65d0c57902c0eb6` (last modified 2026-08-05).
  This is the authors' own copy of A11y-CUA with video and audio removed. Its card
  states that all other files are identical to the full dataset.
- The full dataset `berkeley-hci/A11y-CUA` is 176.3 GB, of which 110.1 GB is `.mp4`
  video and 62.4 GB is `.wav` audio (measured from the Hugging Face file listing).
  None of that is usable by a text-only checker, so it was not downloaded.
- Downloaded: 13,024 files, about 2.9 GB, into `data/raw/Reduced-A11y-CUA/`.
- Skipped on purpose: 857 `.html` page dumps (0.88 GB). They are raw web pages, not
  accessibility text.
- One extra file was fetched from the full dataset because it is the only agent run log
  that exists: `Qwen3-VL-32B-Instruct/Default/qwen-cua-default-qwen3-vl-32b-instruct.log`
  (1.4 MB), saved in `data/raw/A11y-CUA-extras/`.
- All 13,024 JSON files parsed without error.

## 3. Schema (what is actually in a session)

Folder layout (confirmed on disk):

```
BLVU/BLVU1..BLVU8/{task_id}/              blind and low-vision users (JAWS screen reader)
SU/SU1..SU8/{task_id}/                    sighted users
Claude-Sonnet-4.5/{Default|Magnifier|Screen Reader}/{task_id}/
Qwen3-VL-32B-Instruct/{Default|Magnifier|Screen Reader}/{task_id}/
```

Files inside one session folder:

| File | What it holds |
|---|---|
| `metadata_{task_id}.json` | Task text, success label, start/end time, list of apps and files. |
| `{order}_{app}.json` | Event log for one app: every key press, click, scroll. |
| `{order}_{app}_{timestamp_ms}_a11y_tree.json` | One desktop accessibility-tree snapshot. |
| `web_logs/web_tab{n}_{timestamp_ms}.json` | Browser events for one tab. |
| `web_logs/web_tab{n}_{timestamp_ms}_a11y_tree.json` | One "web tree" for that tab. |

### 3.1 Metadata

- `task`: `task_id`, `task_title`, `instruction`, `context`, `task_group`, `familiarity`,
  `difficulty_before`, `difficulty_after` (1,308 of 1,320), **`success`** (true/false,
  present in all 1,320), `failure_reason` (77 sessions), `failure_notes` (50 sessions).
- `session`: `started_at`, `ended_at` (Unix seconds; `ended_at` is missing in 12
  sessions), `folder`, `applications` (each with `order`, `app`, `log_file`,
  `a11y_tree_files`, `events`, `tabs`).
- `accessibility`: Windows accessibility settings at session start (1,317 of 1,320).

Task text is where the brief expected it: `task.instruction` plus `task.context`.
11 of the 60 task ids have more than one wording of the instruction across sessions.

### 3.2 Desktop accessibility trees

- A nested JSON object. Every node has exactly these fields: `name`, `control_type`,
  `automation_id`, `bounding_rectangle`, `children`. (212 of 219,715 nodes are
  `{"error": ...}` placeholders.)
- **There is no state information.** No checked/selected/expanded/enabled flag, no
  value of a text field, no focus marker. The brief assumed "names and states"; only
  names are present.
- **Depth is capped at 4.** 4,945 of 6,528 trees (76%) reach the cap, so deeper content
  (document text, most cells, most list items) is cut off.
- Size: median 22 nodes per tree (mean 33.7, max 1,304). Flattened to one
  `control_type "name"` line per node, the median tree is 661 characters (90th
  percentile 2,096, max 50,975). Truncation of long inputs will rarely be needed for
  desktop trees.
- A snapshot covers **one window**, not the whole screen. A dialog and the application
  behind it are separate snapshots.

### 3.3 Web trees

- Not a browser accessibility tree. It is a dump of every HTML element under
  `document.body` with `tag`, `id`, `class`, `role`, `ariaLabel`, `name`, `href`,
  `text` (first 200 characters of visible text) and, for some elements, `value`.
  It includes `<style>` and other non-visible elements.
- Median 1,888 elements per tree, median depth 28, about 3.2 MB per file.
  These will need heavy filtering and truncation before a small model can read them.
- **One tree per browser tab**, written when the page loads (source: the recorder's
  `web_logger/content.js` and `web_logger_server.py`; the file name is fixed per tab).
  857 trees exist for 1,264 recorded tabs, in 353 sessions. There is never a
  before/after pair for the same page.

### 3.4 Event logs

- Each event has `timestamp` (Unix seconds), `event`, `window` (application, title,
  bounds), `element_under_keyboard_focus` (name and control type),
  `element_under_cursor`, `cursor_position`.
- Types and counts: `key_press` 101,099, `mouse_move` 57,529, `hotkey` 20,274,
  `mouse_click` 16,870, `mouse_up` 15,600, `scroll` 7,150, `drag_drop` 671.
- Inconsistency: `event` is a dictionary in 202,311 rows but a bare string such as
  `"mouse_click"` in 16,882 rows. 14 rows use an older flat layout.
- The event logs are the only place where a Save/OK click can be seen directly
  (the name of the clicked or focused element), and the window title often changes
  after a save. This is text a screen reader would also announce.

## 4. Counts

| Group | Sessions | Success = true | Desktop trees | Web trees |
|---|---|---|---|---|
| BLVU (8 people x 60 tasks) | 480 | 406 (84.6%) | 2,585 | 374 |
| SU (8 people x 60 tasks) | 480 | 475 (99.0%) | 2,558 | 341 |
| Claude-Sonnet-4.5 (3 conditions x 60) | 180 | 89 | 1,046 | 135 |
| Qwen3-VL-32B-Instruct (3 conditions x 60) | 180 | 12 | 373 | 7 |
| **Total** | **1,320** | **982** | **6,562** | **857** |

- Tasks: 60 distinct task ids, each with exactly 22 sessions.
- Agent success by condition: Claude Default 47/60, Screen Reader 25/60, Magnifier
  17/60. Qwen Default 12/60, Screen Reader 0/60, Magnifier 0/60.
- Desktop snapshots per session: min 0, median 4, mean 4.97, 90th percentile 10, max 31.
  58 sessions have none (53 of them are Qwen runs with empty logs) and 114 have exactly
  one.
- Session length: median 140 s, mean 246 s.

Differences from the dataset card (reported as found, cause unknown):

- The card says 6,838 accessibility trees. On disk there are 6,562 desktop + 857 web =
  7,419.
- The card says 230,488 desktop events. The log files contain 219,193 event rows, and
  the `events` fields in the metadata add up to 270,555.
- 34 desktop trees in 15 sessions have timestamps outside their session's start/end
  window (leftovers from another recording attempt). They are counted above but left
  out of the timing and pair analysis below.

## 5. When snapshots are taken

The brief's belief was "only on a window switch or every ~15 seconds".

What the recorder's source code says (`main.py` in
`github.com/gmananya/Computer-Use-Recorder`, commit `91f79b8`):

1. The mode is `focus_only`: a snapshot is attempted only when the user's next action
   lands in a **different window** than the previous action.
2. `_A11Y_RECAP_COOLDOWN = 15.0`: the same window is not captured again within 15 s.
3. Even after 15 s, the capture is skipped if the window's top-level children
   (type and name of the first 24) are unchanged.

So there is no periodic capture. A change that happens inside a window that keeps focus
is never snapshotted.

What the data shows:

- 5,226 of 6,528 snapshots (80%) fall on the first event of a session or on an event
  whose window differs from the previous event's window. 105 (1.6%) do not. For 1,197
  (18%) no event with that timestamp exists in the logs, so they cannot be checked.
- 59% of gaps between consecutive snapshots in a session are under 15 s (median gap
  10.9 s). This is consistent with the code: the cooldown is per window, and moving
  between windows produces quick successive snapshots.
- The last snapshot of a session is taken a median of 37 s before the session ends,
  with a median of 34 further user actions after it. Only 209 of 1,262 sessions (17%)
  have no action after their last snapshot.

Caveat: I assumed the public recorder code is the version used for the recordings.
The 80% agreement supports that but does not prove it.

## 6. Before/after pairs around the final confirming step

Method. A "confirming action" is an event in the log that is (a) Ctrl+S, Ctrl+Shift+S
or F12, or (b) a mouse click, or Enter/Space on a focused button, where the element's
name is exactly one of: Save, Save As, OK, Apply, Confirm, Send. The *last* such action
in a session is taken as the candidate final step. "Before" is the nearest snapshot at
or before it; "after" is the nearest snapshot after it.

| Step | Sessions | Distinct tasks |
|---|---|---|
| All sessions | 1,320 | 60 |
| Have at least one confirming action | 185 | 34 |
| ...and a snapshot before and a snapshot after it | 136 | 33 |
| ...and the two snapshots' text differs | 135 | 32 |
| ...and a confirm button is visible before and not after | 82 | 27 |
| ...and the "before" window is a Save dialog | 29 | 8 |

So the "dropped because identical" count the brief asked for is 1 of 136. That number
is misleading on its own: the two snapshots almost always differ because they are
usually of **different windows**, not because the change is visible.

How clean are these candidates? I looked at a fixed random sample of 24 of the 136
(window titles and task titles only, not the videos):

- 7 look like the true final step of the task (for example the Save As dialog in
  "Save webpage as PDF" and "Convert Excel to CSV").
- 5 are the OK button of a "Viewing" prompt shown when a document is *opened*, at the
  start of the task.
- The rest are mid-task dialogs (Properties, Choose Theme, Browse for Folder), Ctrl+S
  presses with no dialog in either snapshot, or cases followed by hundreds of further
  actions.

If that sample is representative, roughly 30 to 60 sessions give a genuine
final-step pair, concentrated in about 8 tasks, and mostly from sighted users (23 of
the 29 Save-dialog pairs are SU, 5 are Claude, 1 is BLVU). This estimate is rough.

Two looser counts, for completeness:

- 1,148 sessions have two or more desktop snapshots, and in 1,129 the last two differ.
  These are just the last two windows touched, not a before/after of anything.
- 351 sessions contain at least one snapshot showing a Save/OK/Apply/Send button, and
  305 have a later, different snapshot. Many of these are mid-task dialogs such as the
  Windows "Run" box.

Also relevant: in 46 sessions the *last* snapshot still shows a confirm button, and 32
of those sessions are labelled successful. In this dataset a dialog in the last
snapshot does not mean the task was left unfinished; it usually means no later snapshot
was taken.

## 7. Agent runs that stopped early

The brief asks to add real "not_done" cases from agent runs that stopped early.

- 259 agent sessions are labelled unsuccessful (91 Claude, 168 Qwen). 54 of them have
  no events and no snapshots at all (53 Qwen, 1 Claude).
- **No agent session has a `failure_reason`.** That field exists only for 77 human
  sessions. The card says agent success was decided by manual outcome verification.
- **There is no record of what the agent reported at the end** in the session folders.
  The one run log that exists (Qwen, Default condition) covers 60 tasks: the agent
  declared success in 2 of them, and both are labelled successful. In the other 58 it
  never declared completion. So this log contains zero "said done but was not" cases.
  No such log exists for Claude or for the other Qwen conditions.

So unsuccessful agent sessions can be used as real negative examples, but the dataset
does not say *why* they failed, and "skipped the final Save" cannot be separated from
"got lost at step 2" without watching the videos or reading the event logs by hand.

## 8. What differs from the brief, and what I recommend

| Brief assumed | What is there |
|---|---|
| Trees give names and states | Names and control types only. No states or values. Depth capped at 4. |
| A snapshot of the final screen | Usually not captured (17% of sessions have nothing after the last snapshot). One window per snapshot. |
| Snapshots every ~15 s | Only when a window gains focus. 15 s is a per-window cooldown. |
| Before/after pair for most sessions | Roughly 30 to 60 genuine final-step pairs, in about 8 tasks. |
| Agent runs that stopped early, identifiable | Success label only. No failure reason, no agent "done" message. |
| Web accessibility trees | Raw HTML element dumps, one per tab at page load. |

A further design problem, independent of the data: if "not_done" examples are *defined*
as "a Save/OK dialog is still open", then the rules checker, which looks for exactly
that, will score close to 100% by construction. The comparison between checkers would
then say little.

**Recommendation: keep the research question, change where the test examples come
from.** Three sets, reported separately:

- **Set A, A11y-CUA dialog pairs (small, real).** Hand-verify the 136 candidates and
  keep the genuine final-step pairs. Expect a few dozen. Good as a sanity check, too
  small and too narrow to carry the project.
- **Set B, A11y-CUA real outcomes (large, hard).** One example per session: the task
  plus all of that session's snapshots in order, labelled with the dataset's own
  `success` flag (982 done, 338 not done; 281 of the 338 have at least one desktop
  snapshot). Agent failures are
  tagged as "real". This avoids the circular labelling above. Expect weak results
  because of the missing states and missing final screens; that would be an honest
  finding about what today's logged accessibility data can support.
- **Set C, a small set recorded for this project (clean, direct).** A short capture
  script that saves the full accessibility tree, with states and values and no depth
  cap, immediately before and after the final step, for about 30 to 40 tasks whose last
  step is Save / OK / Apply / Send, on your own Windows machine. This is the only way
  to test the actual research question (is screen-reader text enough?) without the
  recorder's limits. Cost: roughly two to three hours of your time doing the tasks.

The recorder repository also has a `tasks-list.json` with a written "Task End State"
for each task (56 of the dataset's 60 tasks match it by id and title). That is a
ready-made description of "done" and would be useful to the checklist method.

Split by task remains possible for Set B (60 tasks). For Set A it is not meaningful
with about 8 tasks.

## 9. Things I have not verified

- I read only the abstracts of the two papers. Both exist on arXiv (2602.09310 and
  2609.00524). The second abstract mentions "termination failures". Neither abstract
  states the specific "skips the final step but reports Done" finding, so that claim
  should be checked against the full text before it goes into the write-up.
- The 24-session manual review used window and task titles, not the videos.
- Why the card's tree and event totals differ from the files.
- Whether the public recorder code is exactly the version used for recording.

## 10. How to reproduce

From the project root, in a terminal:

```
.venv\Scripts\python.exe scripts\download_data.py
.venv\Scripts\python.exe -I scripts\inspect_data.py
```

The first command downloads about 2.9 GB and takes roughly 45 minutes because
Hugging Face limits anonymous users to 3,000 requests per 5 minutes. The second takes
a few minutes and rewrites `docs/data_report_numbers.json`.
