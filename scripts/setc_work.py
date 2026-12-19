"""Clean starting state and outcome checks for recording Set C.

Usage (from the project root):
    .venv\\Scripts\\python.exe scripts\\setc_work.py templates          # make the clean template files once
    .venv\\Scripts\\python.exe scripts\\setc_work.py reset TASK         # fresh work folder for one task
    .venv\\Scripts\\python.exe scripts\\setc_work.py check TASK PHASE   # check the real outcome

Every recorded task works only inside WORK (D:\\setc_work). Before each task, `reset` moves
whatever is in WORK into data/setc/work_archive/<time>/ (nothing is deleted) and copies in
the clean template files that task starts from, so no task sees another task's edits.

`check` looks at the real result where a file can show it (the file was saved, the PDF or
CSV exists) and stores the result next to the recording. A "before" or "cancelled" screen
must not have the outcome; an "after" screen must. A mismatch exits with an error: the
recording is then redone, never relabelled. Tasks whose outcome lives only inside the open
app (formatting not yet saved, a canvas size) have no file check; they are reviewed by hand.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = Path("D:/setc_work")
TEMPLATES = ROOT / "data" / "setc" / "templates"
ARCHIVE = ROOT / "data" / "setc" / "work_archive"
CAPTURES = ROOT / "data" / "setc" / "captures"

# which clean files each task starts from (copied into WORK by `reset`)
STARTS = {
    "paint_resize": ["shape.png"], "paint_image_properties": ["shape.png"],
    "word_export_pdf": ["notice.docx"], "word_font_strikethrough": ["notice.docx"],
    "word_line_spacing": ["notice.docx"], "word_margins": ["notice.docx"],
    "word_insert_table": ["notice.docx"], "word_replace_all": ["notice.docx"],
    "excel_format_currency": ["data.xlsx"], "excel_insert_function": ["data.xlsx"],
    "excel_sort": ["data.xlsx"], "excel_data_validation": ["data.xlsx"],
    "ppt_footer_all": ["update.pptx"],
    "explorer_rename": ["shopping.txt"], "explorer_readonly": ["groceries.txt"],
    "explorer_new_folder": ["shopping.txt"],
}


def _file_saved(name: str):
    def check() -> tuple[bool, str]:
        path = WORK / name
        return path.is_file() and path.stat().st_size > 0, f"{path} exists: {path.is_file()}"
    return check


def _csv_saved() -> tuple[bool, str]:
    path = WORK / "scores.csv"
    if not path.is_file():
        return False, f"{path} does not exist"
    first = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()[:1]
    return first == ["Name,Score"], f"{path} first line: {first}"


def _renamed() -> tuple[bool, str]:
    old, new = WORK / "shopping.txt", WORK / "groceries.txt"
    if old.exists() == new.exists():
        raise RuntimeError(f"exactly one of {old.name} and {new.name} must exist; the folder has "
                           f"{sorted(p.name for p in WORK.iterdir())}. Reset and redo this recording.")
    return new.is_file(), f"{old.name} exists: {old.exists()}, {new.name} exists: {new.is_file()}"


def _read_only() -> tuple[bool, str]:
    path = WORK / "groceries.txt"
    if not path.is_file():
        raise FileNotFoundError(f"{path} does not exist; run `setc_work.py reset explorer_readonly` first")
    writable = bool(path.stat().st_mode & stat.S_IWRITE)
    return not writable, f"{path} read-only: {not writable}"


def _folder_made() -> tuple[bool, str]:
    path = WORK / "Invoices"
    return path.is_dir(), f"{path} is a folder: {path.is_dir()}"


# the outcome each task should produce, where a file can show it
CHECKS = {
    "paint_save_png": ("shape.png saved in the work folder", _file_saved("shape.png")),
    "word_save_as": ("notice.docx saved in the work folder", _file_saved("notice.docx")),
    "word_export_pdf": ("notice.pdf exported to the work folder", _file_saved("notice.pdf")),
    "excel_save_csv": ("scores.csv saved with the header Name,Score", _csv_saved),
    "ppt_save_as": ("update.pptx saved in the work folder", _file_saved("update.pptx")),
    "explorer_rename": ("shopping.txt renamed to groceries.txt", _renamed),
    "explorer_readonly": ("groceries.txt is read-only", _read_only),
    "explorer_new_folder": ("folder Invoices exists in the work folder", _folder_made),
    "browser_print_pdf": ("contact.pdf saved in the work folder", _file_saved("contact.pdf")),
}


def make_templates() -> None:
    from docx import Document
    from openpyxl import Workbook
    from PIL import Image, ImageDraw
    from pptx import Presentation

    TEMPLATES.mkdir(parents=True, exist_ok=True)
    doc = Document()
    doc.add_paragraph("Meeting moved to Friday.")
    doc.save(TEMPLATES / "notice.docx")
    img = Image.new("RGB", (259, 54), "white")
    ImageDraw.Draw(img).ellipse((30, 10, 229, 44), outline="black", width=3)
    img.save(TEMPLATES / "shape.png")
    wb = Workbook()
    ws = wb.active
    for row in (("Name", "Score"), ("Ann", 17), ("Bob", 42)):
        ws.append(row)
    wb.save(TEMPLATES / "data.xlsx")
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Quarterly Update"
    prs.save(TEMPLATES / "update.pptx")
    for name in ("shopping.txt", "groceries.txt"):  # File Explorer tasks: the same short list
        (TEMPLATES / name).write_text("eggs\nmilk\nbread\n", encoding="utf-8")
    print("templates:", sorted(p.name for p in TEMPLATES.iterdir()))


def reset(task: str) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    leftovers = list(WORK.iterdir())
    if leftovers:
        dest = ARCHIVE / f"{dt.datetime.now():%Y%m%d-%H%M%S}-before-{task}"
        dest.mkdir(parents=True)
        for p in leftovers:
            shutil.move(str(p), dest / p.name)
        print(f"moved {len(leftovers)} leftover file(s) to {dest.relative_to(ROOT)}")
    for name in STARTS.get(task, []):
        src = TEMPLATES / name
        if not src.is_file():
            raise FileNotFoundError(f"{src} missing; run `setc_work.py templates` first")
        shutil.copy2(src, WORK / name)
    print(f"{WORK} ready for {task}: {sorted(p.name for p in WORK.iterdir()) or 'empty'}")


def check(task: str, phase: str) -> None:
    if task not in CHECKS:
        print(f"{task}: no file can show this outcome; review the {phase} screen by hand")
        return
    what, fn = CHECKS[task]
    passed, details = fn()
    expected = phase == "after"
    record = {"task": task, "phase": phase, "check": what, "outcome_present": passed, "expected": expected,
              "details": details, "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    out = CAPTURES / task / f"check_{phase}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1), encoding="utf-8")
    verdict = "OK" if passed == expected else "MISMATCH"
    print(f"{task} {phase}: {what}? {passed} (expected {expected}) -> {verdict} | {details}")
    if passed != expected:
        sys.exit(f"MISMATCH: the real outcome contradicts the {phase} label; redo this recording")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("templates")
    r = sub.add_parser("reset")
    r.add_argument("task")
    c = sub.add_parser("check")
    c.add_argument("task")
    c.add_argument("phase", choices=["before", "cancelled", "after"])
    args = ap.parse_args()
    if args.cmd == "templates":
        make_templates()
    elif args.cmd == "reset":
        reset(args.task)
    else:
        check(args.task, args.phase)


if __name__ == "__main__":
    main()
