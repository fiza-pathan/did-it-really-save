# Annotation guide: can the screen-reader text show whether the task is finished?

**For:** the two independent annotators (Fiza and Simran)
**Why it matters:** this answers Prof. Zhu's point 2 ("validate whether final snapshots support the labels and report uncheckable cases separately") and gives the project its RQ1 number, the checkability rate. It also fixes which screens the main result is measured on.

---

## 1. Rules that keep the labels independent (please follow strictly)

1. **Work alone.** Don't discuss individual screens with the other annotator until both of you have finished and exported.
2. **Don't look at:**
   - the dataset label (done / not done);
   - any model or checker output;
   - Sai's audit file;
   - the before/after "diff" pages;
   - `INVESTIGATION.md`'s error tables.
   The annotation tool hides all of these.
3. **No AI help.** Don't paste screens into Claude, ChatGPT or any other assistant. The whole point is a human judgement.
4. **Judge only from the text shown.** It's what a screen reader would read. Don't use what you know about how the app usually behaves to fill gaps the text doesn't cover. You may use general knowledge to *read* the text, for example that a window titled "Save As" is a save dialog.
5. **Don't change answers after you export.**

---

## 2. What you see for each screen

- **Task:** what the user asked for.
- **App:** where the task happens.
- **Final screen text:** the accessibility tree of the last screen, one line per element. It's indented by nesting, with the element type, its "name", and sometimes `value="…"` and `[states]`.

Very long screens are shortened in the middle, marked `[... N characters omitted ...]`.

---

## 3. Your three questions per screen

### Q1. What does the text show?

| Answer | Use it when |
|---|---|
| **Shows done** | The text contains positive evidence that the requested result exists, **and** nothing in it is still waiting for confirmation. |
| **Shows NOT done** | The text contains evidence that the task is unfinished: a Save / OK / Apply / Send step still waiting, a value that contradicts the task, or the change visibly missing. |
| **Can't tell** | Neither of the above. The text is consistent with both finished and unfinished. |

**A tie goes to "Can't tell".** If you hesitate between "done" and "can't tell", choose **Can't tell**.

### Q2. If "Can't tell": why? (pick one)

| Code | Meaning |
|---|---|
| `SILENT_OUTCOME` | The result leaves no visible trace on this screen, for example an export to PDF, a screenshot saved to disk, or a setting applied with nothing shown. |
| `CUT_OFF` | The relevant part is missing because the tree is shallow, shortened or incomplete, e.g. the dialog's buttons aren't listed. |
| `NOT_FINAL` | The screen seems to be from before the end of the task, e.g. a different app or page than the task's. |
| `NO_INFO` | The app exposes almost nothing useful (very few lines, no names). |
| `OTHER` | Explain in the note. |

### Q3. Evidence

Copy the **one line** (or two) of screen text that most supports your answer. For "Can't tell", leave it empty or copy the line that comes closest. Add a short note if useful.

Also mark **confidence**: high or low.

---

## 4. Decision rules, with made-up examples

These examples are invented. None comes from the data you'll label.

| Task | Key text on screen | Answer |
|---|---|---|
| Save the note as list.txt | `Window "Save As"` … `Button "Save"` `Button "Cancel"` | **Shows NOT done.** The save dialog is still waiting. |
| Save the note as list.txt | `Window "list.txt - Notepad"`, no dialog, title has no `*` | **Shows done.** |
| Save the note as list.txt | `Window "*list.txt - Notepad"` | **Shows NOT done.** `*` marks unsaved changes. |
| Export the document as PDF | `Window "report.docx - Word"`, Home tab, nothing about PDF | **Can't tell, `SILENT_OUTCOME`.** |
| Turn on dark mode | Settings page with `RadioButton "Dark" [selected]` | **Shows done.** |
| Turn on dark mode | Settings dialog, `Button "Apply"` (enabled) and the Dark option selected | **Shows NOT done.** Apply is still pending. |
| Turn on dark mode | Same dialog but `Button "Apply" [disabled]` | **Shows done.** Already applied. |
| Send the contact form | Page shows `"Thank you, your message was sent"` | **Shows done.** |
| Send the contact form | Form fields still filled in, `button "Send"`, no confirmation | **Shows NOT done.** |
| Resize the image to 50% | Paint window, image area, no size shown | **Can't tell, `SILENT_OUTCOME`.** |
| Rename file to plan.txt | Folder list with `ListItem "plan.txt"` | **Shows done.** |
| Any task | Only 3 lines, e.g. `Pane "Program Manager"` | **Can't tell, `NOT_FINAL`** (or `NO_INFO`). |

**Tips**
- Extensions are often hidden in titles: "notice - Word" can be notice.docx. Don't count a missing extension as evidence against.
- An item that only shows up in an **Undo** list ("Undo Resize") counts as weak evidence. Answer "Shows done" with **low** confidence if nothing else contradicts it, otherwise "Can't tell".
- A **closed** dialog is normal on a finished screen. Don't expect the dialog the user used to still be there.

---

## 5. Practice, then the real set

1. **Practice:** 5 screens, the same for both of you. They aren't part of the real set. After both of you finish the practice, you may compare and discuss **those 5 only**.
2. **Real set:** 200 screens, 100 from Set C (our recordings) and 100 from Set B (real A11y-CUA sessions), in random order. Expect about 1–2 minutes per screen, so 4–6 hours in total. Splitting it over several sittings is fine; the tool saves your progress in the browser.
3. **Export** your CSV from the tool when done, and send it unchanged.

---

## 6. What happens with your labels

- Agreement between you two is measured (Cohen's kappa) and reported in the paper.
- Disagreements are then resolved by discussion, and the resolved label decides:
  - **checkable screens:** your answer matches the dataset label (these give the main result);
  - **uncheckable screens:** your answer is "Can't tell", reported separately by reason and by app;
  - **label conflicts:** your answer contradicts the dataset label, reported as possible dataset errors.
