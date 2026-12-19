# Set C recording protocol

How the Set C recordings were made, and why. Each rule fixes a problem that earlier
recordings actually had, and follows what published computer-use benchmarks do.

## What published benchmarks do (sources at the end)

| Practice | Who does it | Our problem it fixes |
|---|---|---|
| Every task starts from a scripted, known initial state | OSWorld (initial-state configuration per task) | test documents carried edits from earlier tasks, so a "cancelled" screen could already look finished |
| The environment is reset to a clean state before every task | Windows Agent Arena (golden image) | differences between recording days ("Saving...", a different Undo history, different add-ins) gave away the label |
| The real final state is checked by a script, not only by eye | OSWorld (execution-based evaluation scripts) | a label resting only on "Save was pressed" does not prove the file was written |
| Every example is reviewed by an expert; agreement between reviewers is reported | AgentRewardBench (expert review of every trajectory) | the checkability audit was written by one reviewer and checked by a second, who saw the first answers (no independent agreement score yet) |
| The dataset is documented in a standard way | Datasheets for Datasets | no single document said how Set C was made |

## The protocol as carried out

1. **A local work folder.** Every Word, Excel, PowerPoint, Paint and File Explorer task, and the browser PDF task, works only inside
   `D:\setc_work`, a local folder outside OneDrive. This removed the stuck "Saving..." title
   bar. Office still shows the same account status ("Account Error") and language on every
   screen; because it is identical across the screens of a task, it does not hint at the label.
2. **Fresh files for every task.** `scripts/setc_work.py reset TASK` moves whatever is in the
   work folder to `data/setc/work_archive/<time>-before-TASK/` (nothing is deleted) and copies
   in clean template files (`notice.docx`, `shape.png`, `data.xlsx`, `update.pptx`, made by
   `setc_work.py templates`). No task sees another task's edits.
3. **One sitting per task, fixed order.** Set up the task -> record BEFORE (final step not yet
   done) -> press Cancel or Esc instead of the final step -> record CANCELLED -> in the same
   app session, set up the final step again and do it -> record AFTER. The three screens are
   minutes apart, so they differ only by the outcome.
4. **The real outcome is checked by a script.** For tasks whose result is a file (save, save
   as, export, CSV, rename, read-only mark, new folder), `setc_work.py check TASK PHASE` runs
   after each screen: the outcome must be absent after BEFORE and CANCELLED, and present after
   AFTER (the CSV must start with `Name,Score`; a renamed file must exist under exactly one of
   its two names). For the four Windows settings tasks, the saved setting was read from the
   registry after each recording and the user's own setting was restored afterwards. The result is stored as `check_PHASE.json` next to the recording. A recording
   whose check disagrees with its label is re-recorded, never relabelled. Tasks whose outcome
   lives only inside the open app (formatting, canvas size, alarms) have no script check and
   are reviewed by hand.
5. **No duplicates.** Within each set, examples with the same task and the same final screen
   text are merged and the number is reported (Set A: 20 merged, 54 -> 34; Set B: 150 merged,
   1,262 -> 1,112, counted over dev and test together). Copies with different labels are all
   kept: in Set B, 62 examples share task and final screen with an example of the opposite
   label. A Set C cancelled screen identical to its completed screen is dropped (1:
   word_export_pdf, because exporting a PDF leaves the Word window unchanged).
6. **Personal data is scrubbed in the data build.** `src/didsave/scrub.py` replaces the
   owner's name (read from a local file that is never shared or committed), non-standard
   folder names and file names not mentioned in the task. Raw captures are kept unchanged.
7. **Checkability audit.** Every cancelled screen is labelled by hand: can a careful reader
   tell from this text alone that the task is unfinished? (yes / no / unsure).
   `data/annotations/checkability_audit.csv` holds the answers; results are reported
   separately for each answer.

## Known limitations

- **Single-step setting.** In each recording the final step is the only change since the
  file was opened. A cancelled screen therefore shows an empty Undo list ("Can't Undo"),
  while a completed screen names the action ("Undo Setup Margins"). That is a genuine
  consequence of the outcome, but it would not hold for a real agent that made many edits
  before the final step. Results on the five tasks where Undo is the only evidence
  (excel_data_validation, paint_resize, ppt_footer_all, word_line_spacing, word_margins) are
  reported as their own slice and should not be read as general ability.
- **Older recordings.** The Clock, Notepad and Snipping Tool tasks were recorded between
  2026-11-17 and 2026-11-26, before this protocol; the 19 Office and Paint tasks were
  re-recorded under it (2026-11-28), and the 4 Windows settings and 3 File Explorer tasks
  were recorded under it (2026-11-28 to 2026-11-30).
- **Reopened dialogs.** Pressing Cancel (and, for the read-only task, OK) closes the dialog, so
  the dialog was opened again before recording, to show the saved state. These screens show a
  freshly opened dialog rather than the moment right after the click. They are tagged
  (`reopened_dialog` in `set_c.jsonl`, 6 screens) and the results are also reported without
  them. Tasks whose dialog stays open after the final Apply are tagged
  `dialog_open_when_done` (4 tasks) and reported as their own row.
- **Leftover bookmark.** Recording the dropped bookmark task (below) left a bookmark of
  `contact.html` in the test Chrome profile. The task recorded after it,
  browser_print_pdf, therefore shows `Button "Edit bookmark for this tab"` on its after
  screen (its before and cancelled screens are covered by the print window and show no
  bookmark button). It says nothing about whether the PDF was saved.
- **Silent saves.** For browser_print_pdf, word_export_pdf and snip_save the finished screen
  shows no text confirming the save (no file name, no message); the file check confirms it
  on disk. Strict checkers may flag these done screens.
- **Dropped task.** "Bookmark the contact page under the name 'Contact form'" was planned
  with Done in Chrome's bookmark bubble as the final step. Recording it showed that Chrome
  creates the bookmark as soon as Ctrl+D is pressed and saves the name while it is typed;
  Done only closes the bubble. The final click does not decide the outcome, so its "before"
  screen could not honestly be labelled not done. The task was dropped (2026-11-30) and its
  one recording kept in `data/setc/captures_retired/browser_bookmark_dropped_2026-11-30/`.
  It stays in `tasks.json`, marked `"dropped"`, so the random dev/test split of the other
  tasks does not change; the build skips it. 36 tasks remain, all recorded.
- **Review of the audit is not independent.** The audit answers were written by an AI
  assistant and checked on 2026-11-30 by the project author (SB), who read each cancelled
  screen next to its finished screen and agreed with all 29. Because the checker saw the
  first answers, this is a spot-check, not an independent second annotation, so no
  agreement score (Cohen's kappa) can be reported. The labels themselves (before / cancelled
  = not done, after = done) follow from how each screen was recorded and, for file and
  settings tasks, from the script or registry check.

## Still to do

- **Second reviewer.** A second person answers, for every Set C screen and without seeing the
  first answers: "Is the label right?" and "Can the outcome be read from this text alone?".
  Agreement is reported (Cohen's kappa) and disagreements are settled by discussion.
- **Optional: "looks done but wrong" screens.** Screens where the final step was done with a
  mistake (wrong name, wrong format, wrong value). These are what a smarter checker should
  catch and simple rules cannot.
- **Datasheet.** `docs/datasheet_setc.md`, answering the Datasheets for Datasets questions.

## Sources

- OSWorld: https://os-world.github.io and arXiv:2404.07972
- Windows Agent Arena: https://github.com/microsoft/WindowsAgentArena and arXiv:2409.08264
- AgentRewardBench: https://agent-reward-bench.github.io and arXiv:2504.08942
- Datasheets for Datasets: arXiv:1803.09010
