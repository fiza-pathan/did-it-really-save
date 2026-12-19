# Did It Really Save? Full Research Plan

**Team 13, CS541 Research Track.** Built from the proposal, the midterm slides and Prof. Zhu's feedback. No dates, no record of work already done.

## Prof. Zhu's feedback, and where this plan addresses it

| Feedback | Addressed in |
|---|---|
| The four checkers and the metrics look like an evaluation, not a solution | Steps 1, 5, 9 |
| Specify how checklists are built | Step 5 |
| Use grouped held-out tasks | Step 4 |
| Validate whether final snapshots support the labels; report uncheckable cases separately | Step 3 |
| Mention the method and metrics earlier in the talk | Step 12 |

---

## Step 1: Fix the research question and separate the method from the evaluation

- **Main question:** can we detect that a task is not truly finished using only screen-reader text, and can that checker run locally?
- **Break it into three sub-questions you can answer:**
  - **RQ1, checkability:** how often does the final screen-reader text show whether the task was finished at all?
  - **RQ2, detection:** on screens that can be checked, does our checklist checker catch unfinished tasks better than simpler approaches?
  - **RQ3, local:** does the checker still work on a small open model, and does 4-bit compression make it miss more unfinished tasks?
- **Name the solution explicitly.**
  - The **contribution** is the checklist checker.
  - Rules, "just ask" and the generic verifier are **baselines**.
  - Catch rate and the other metrics are **how you test it**.
  - Every later step, and the talk, should follow this split.

## Step 2: Build the dataset

- Download the public A11y-CUA data and list every session: task, app, user group (blind/low-vision, sighted, agent), success label and failure reason.
- Reproduce the published success rates (84.6% / 78.3% / 41.7%) to confirm you are reading the data correctly.
- For each session, take the **final accessibility-tree snapshot** and turn it into the text a screen reader would expose. Write down the conversion rules: which roles, names and states you keep, and in what order.
- Store each example as a fixed record: task text, screen-reader text, success label, app, group, failure reason.
- Mark the **"omitted final confirmation" subset** using the failure reasons.

## Step 3: Check whether each snapshot supports its label (feedback point 2)

- **Write an annotation guide.** For each example, the annotator reads only the task and the screen-reader text and picks one answer:
  - the text shows the task **is done**
  - the text shows it **is not done**
  - **can't tell**, with a reason:
    - Save/OK/Apply control cut off by the 4-level tree depth
    - snapshot not the true final screen
    - the app exposes nothing useful
- **Two team members annotate independently** on the same examples, without seeing each other's answers or the dataset label.
- **Measure agreement** with Cohen's kappa, then resolve disagreements together and keep a final label per example.
- **Compare with the dataset label.** Where the text contradicts it, record that.
- **Outputs:**
  - The **checkable set**, used for detection results.
  - The **uncheckable set**, reported separately with counts by reason and by app.
  - The **checkability rate per app**, which answers RQ1 and is a finding for app makers even if it is low.

## Step 4: Split by task, keeping test tasks held out (feedback point 1)

- **Group by task, not by session.** All sessions of one task (every user and the agents) go entirely into dev or entirely into test, so no checker can learn a task.
- **Dev tasks** are the only ones used to write prompts, design templates, pick few-shot examples and tune thresholds.
- **Test tasks** stay unseen until everything is frozen, and each checker runs on them **once**.
- Optionally, also hold out a whole app (train on the others, test on it) to show the method transfers to new software.
- Fix the random seed and publish the list of tasks in each split.

## Step 5: Specify how checklists are built (feedback point 1, the core)

Write it as a recipe someone else could rebuild.

### 5a. Building the checklist

1. **Input:** the task text and the app name only. The checklist is built *before* looking at the final screen, so it can't simply copy what's there.
2. **Items describe the end state, not the steps.**
   - Fine: "File report.docx exists with title X."
   - Not allowed: "User clicked File menu." Past actions aren't visible on the final screen.
3. **The final item is always "final confirmation done."** It comes from a **per-app commit template**, for example:
   - no Save As or unsaved-changes dialog open
   - no OK/Apply/Cancel dialog pending
   - no "unsaved" marker in the title
4. **Limits:**
   - a fixed maximum number of items
   - no wording that only works for one task
   - file names matched loosely, not character for character
5. **Store the checklists** so every model is checked against exactly the same ones.

### 5b. Checking each item

- The model labels each item **satisfied / violated / can't tell**.
- It must **quote the line** of screen-reader text that supports its answer. An answer without a quote counts as can't tell.

### 5c. Combining the items into one answer

- Any item violated → **not done**, with a reason ("Not done: the Save window is still open").
- Commit item can't tell → **can't tell**.
- Otherwise → **done**.

### 5d. Output

- The answer plus a one-line explanation.
- The checker flags and never acts.

## Step 6: Build the baselines under the same conditions

- **Always "done":** the trivial floor.
- **Rules, no AI:** an open Save/OK/Apply window means not done.
- **Just ask:** an LLM reads the task and the text and answers whether it is finished.
- **Generic verifier:** the VLAA-GUI-style verifier, adapted to text.
- All of them get the same inputs and the same option to answer "can't tell," and all are tuned only on dev tasks.

## Step 7: Define the metrics before running anything

- **Coverage:** the share of examples a checker answers, not "can't tell."
- **Catch rate:** the share of unfinished tasks flagged. This is the primary metric, because a miss is the costly error for a blind user.
- **False-alarm rate:** the share of finished tasks wrongly flagged.
- **F1 and accuracy** on answered examples.
- **95% bootstrap intervals, resampled by task**, and **paired tests** (McNemar's test) comparing the checklist with each baseline.
- **Success criterion, written down in advance:** the checklist beats the rules and the generic verifier on catch rate at a comparable false-alarm rate. If rules win, report that as a finding.

## Step 8: Run the main experiment (answers RQ2)

- Run every checker once on the test tasks with a cloud model.
- Report results on:
  - the checkable set (main result)
  - the omitted-final-confirmation subset
  - each app separately
  - each group separately (human vs agent sessions)
- Report the uncheckable set separately. Don't mix it into the accuracy numbers.

## Step 9: Ablations, to show the method is what makes the difference

Remove one part at a time and re-run on the test set:

- Remove the commit item.
- Remove the per-app templates.
- Remove the required quotes.
- Allow process items.

Each ablation shows which part of the checklist method matters. This is what turns "an evaluation" into "a solution with evidence."

## Step 10: Run locally (answers RQ3)

- Run the best checker on an open model of about 8B parameters in **FP16 vs 4-bit (AWQ)**, with the same checklists, prompts and test set.
- Report:
  - catch rate, false-alarm rate, coverage
  - **unreadable or garbled replies**
  - speed and memory
- Key comparison: does 4-bit miss more unfinished tasks than full precision and than the cloud model?

## Step 11: Error analysis

- Take 30–50 checker mistakes from the test set and group them into types:
  - wrong checklist item
  - commit not visible in the text
  - model misread the text
  - label error
  - and so on
- Turn each type into a recommendation:
  - for agent builders (for example, always confirm the commit step before saying "Done")
  - for app makers (for example, expose the save state in the accessibility tree)

## Step 12: Deliverables

### Final talk, in this order

1. Problem in one slide.
2. **Method and metrics** (the checklist recipe, the grouped split, catch rate and coverage).
3. Checkability results (RQ1).
4. Detection results against the baselines (RQ2).
5. Ablations.
6. Local results (RQ3).
7. Error types and recommendations.
8. Limits.
9. Related work stays brief, after the method.

### Report

4 pages in ACL format, with the same structure. The full checklist spec and annotation guide go in an appendix.

### Repo

- data preparation
- splits
- checklists
- checkers
- cached model outputs
- one command that rebuilds every table

---

## Definition of done

- [ ] Sub-questions RQ1–RQ3 each have a reported answer.
- [ ] The checklist method is specified precisely enough to rebuild.
- [ ] Dev and test are split by task, and the test set was run once.
- [ ] Snapshots were audited independently by two people, with kappa reported.
- [ ] Uncheckable cases are reported separately, by reason and by app.
- [ ] The checklist is compared with every baseline, with intervals and paired tests.
- [ ] Ablations are done.
- [ ] Local FP16 vs 4-bit results are reported.
- [ ] Error taxonomy and recommendations are written.
- [ ] Talk with method and metrics up front, the report, and a public repo are finished.
