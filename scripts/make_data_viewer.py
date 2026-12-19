"""Write data/processed/data_viewer.html: a page for browsing the dataset by hand.

Usage (from the project root):
    .venv\\Scripts\\python.exe scripts\\make_data_viewer.py

Open the file in any browser. It shows every example of Sets A, B and C: the task,
the label, and the screen text exactly as the checkers receive it (for Set B, only the
last snapshot). Examples of the same task (before / after / cancelled) are shown side by
side, with the lines that differ between them highlighted. Nothing is sent anywhere.
"""
from __future__ import annotations

import csv
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from didsave.evaluate import final_snapshot  # noqa: E402

DATA = ROOT / "data" / "processed"
AUDIT = ROOT / "data" / "annotations" / "checkability_audit.csv"
OUT = DATA / "data_viewer.html"
FIELDS = ("id", "set", "split", "label", "origin", "label_source", "variant", "task", "missing_step",
          "task_id", "seconds_last_snapshot_to_end", "n_snapshots")
ORDER = {"before": 0, "after": 1, "cancelled": 2}


def load() -> list[dict]:
    audit = {}
    if AUDIT.is_file():
        with open(AUDIT, encoding="utf-8", newline="") as f:
            audit = {r["id"]: f'{r["outcome_visible"]}: {r["note"]}' for r in csv.DictReader(f)}
    groups: dict[str, dict] = {}
    for name in ("c", "a", "b"):
        with open(DATA / f"set_{name}.jsonl", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                ex = {k: r.get(k) for k in FIELDS}
                ex["screen"] = final_snapshot(r["a11y_text"])
                ex["audit"] = audit.get(r["id"])
                if r["set"] == "B":
                    ex["variant"] = "final screen"
                key = r.get("pair_id") or r["id"]
                g = groups.setdefault(key, {"key": key, "set": r["set"], "split": r["split"], "task": r["task"],
                                            "examples": []})
                g["examples"].append(ex)
    for g in groups.values():
        g["examples"].sort(key=lambda e: ORDER.get(e["variant"] or "", 9))
    return list(groups.values())


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dataset Viewer</title>
<style>
:root { --bg:#fcfcfb; --panel:#f3f2ef; --ink:#0b0b0b; --muted:#52514e; --line:#dcdad4; --hit:#fff1b8;
        --done:#1b7f4b; --notdone:#b3261e; --chip:#e6e5e1; }
@media (prefers-color-scheme: dark) { :root { --bg:#1a1a19; --panel:#242423; --ink:#f0efec; --muted:#c3c2b7;
        --line:#3a3a38; --hit:#4d4316; --done:#4cc38a; --notdone:#ff8a80; --chip:#33332f; } }
* { box-sizing:border-box; } body { margin:0; background:var(--bg); color:var(--ink);
  font:14px/1.45 system-ui, sans-serif; display:flex; height:100vh; }
#side { width:340px; min-width:260px; border-right:1px solid var(--line); display:flex; flex-direction:column; }
#filters { padding:12px; border-bottom:1px solid var(--line); display:grid; gap:8px; }
#filters label { font-size:12px; color:var(--muted); } select, input { width:100%; padding:6px; background:var(--panel);
  color:var(--ink); border:1px solid var(--line); border-radius:6px; font:inherit; }
#count { font-size:12px; color:var(--muted); } #list { overflow:auto; flex:1; }
.item { padding:9px 12px; border-bottom:1px solid var(--line); cursor:pointer; }
.item:hover, .item.on { background:var(--panel); } .item .t { font-size:13px; } .item .k { font-size:11px; color:var(--muted); }
#main { flex:1; overflow:auto; padding:16px 20px; } h1 { font-size:18px; margin:0 0 4px; }
.meta { color:var(--muted); font-size:12px; margin-bottom:12px; }
.cols { display:grid; gap:12px; } .col { border:1px solid var(--line); border-radius:8px; overflow:hidden; min-width:0; }
.head { padding:8px 10px; background:var(--panel); border-bottom:1px solid var(--line); font-size:12px; }
.chip { display:inline-block; padding:1px 8px; border-radius:10px; background:var(--chip); font-size:11px; margin-right:4px; }
.done { color:var(--done); font-weight:600; } .not_done { color:var(--notdone); font-weight:600; }
pre { margin:0; padding:8px 10px; font:12px/1.4 ui-monospace, Consolas, monospace; white-space:pre-wrap;
  word-break:break-word; max-height:70vh; overflow:auto; } .diff { background:var(--hit); display:block; }
.help { color:var(--muted); font-size:12px; margin:8px 0 14px; } .small { font-size:12px; }
@media (max-width: 760px) { body { flex-direction:column; height:auto; } #side { width:100%; max-height:45vh; } }
</style></head><body>
<div id="side"><div id="filters">
  <div><label>Set</label><select id="fset"><option value="">All sets</option><option value="C">C: our recordings</option>
    <option value="A">A: dataset pairs</option><option value="B">B: real sessions</option></select></div>
  <div><label>Split</label><select id="fsplit"><option value="">dev and test</option><option>test</option><option>dev</option></select></div>
  <div><label>Label</label><select id="flabel"><option value="">any</option><option value="not_done">has a not-done screen</option>
    <option value="done">has a done screen</option><option value="cancelled">has a cancelled screen</option></select></div>
  <div><label>Search (task or id)</label><input id="fq" placeholder="e.g. excel, Gym, BLVU"></div>
  <div id="count"></div></div><div id="list"></div></div>
<div id="main"><h1>Pick an example on the left</h1>
<p class="help">Each entry is one task. For Sets A and C you see its screens side by side (before / after / cancelled).
Yellow lines are lines that do not appear in the neighbouring screen, so they show what changed.
For Set B you see only the last snapshot, which is exactly what the checkers read.</p></div>
<script>
const GROUPS = __DATA__;
const $ = id => document.getElementById(id);
function esc(s) { return String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }
function matches(g) {
  const s = $("fset").value, sp = $("fsplit").value, lb = $("flabel").value, q = $("fq").value.trim().toLowerCase();
  if (s && g.set !== s) return false;
  if (sp && g.split !== sp) return false;
  if (lb === "cancelled" && !g.examples.some(e => e.variant === "cancelled")) return false;
  if ((lb === "done" || lb === "not_done") && !g.examples.some(e => e.label === lb)) return false;
  if (q && !(g.task + " " + g.key).toLowerCase().includes(q)) return false;
  return true;
}
let current = null;
function renderList() {
  const shown = GROUPS.filter(matches);
  $("count").textContent = shown.length + " of " + GROUPS.length + " tasks/sessions";
  $("list").innerHTML = shown.slice(0, 600).map(g =>
    `<div class="item${g.key === current ? " on" : ""}" data-k="${esc(g.key)}"><div class="t">${esc(g.task.slice(0, 110))}</div>
     <div class="k">${esc(g.key)} · Set ${g.set} · ${g.split} · ${g.examples.map(e => e.variant + "=" + e.label).join(", ")}</div></div>`).join("")
    + (shown.length > 600 ? `<div class="item k">… ${shown.length - 600} more: narrow the filters</div>` : "");
}
function show(key) {
  current = key; const g = GROUPS.find(x => x.key === key); renderList();
  const ex = g.examples, sets = ex.map(e => new Set(e.screen.split("\\n")));
  const cols = ex.map((e, i) => {
    const other = sets[i === 0 ? 1 : 0];
    const lines = e.screen.split("\\n").map(l => (ex.length > 1 && other && !other.has(l))
        ? `<span class="diff">${esc(l) || " "}</span>` : esc(l)).join("\\n");
    const extra = [e.missing_step ? `<div class="small">Missing step (label): ${esc(e.missing_step)}</div>` : "",
      e.audit ? `<div class="small">Hand audit, unfinished task visible from text? ${esc(e.audit)}</div>` : "",
      e.set === "B" ? `<div class="small">Label source: ${esc(e.label_source)} · last snapshot ${esc(e.seconds_last_snapshot_to_end)} s before the end · session had ${esc(e.n_snapshots)} snapshots</div>` : ""].join("");
    return `<div class="col"><div class="head"><span class="chip">${esc(e.variant)}</span>
      label: <span class="${e.label}">${e.label === "done" ? "DONE" : "NOT DONE"}</span>
      <span class="chip">${e.screen.split("\\n").length} lines</span>${extra}</div><pre>${lines}</pre></div>`;
  }).join("");
  $("main").innerHTML = `<h1>${esc(g.task)}</h1><div class="meta">${esc(g.key)} · Set ${g.set} · ${g.split} split</div>
    <div class="cols" style="grid-template-columns:repeat(${ex.length}, minmax(0,1fr))">${cols}</div>`;
}
$("list").addEventListener("click", ev => { const it = ev.target.closest(".item[data-k]"); if (it) show(it.dataset.k); });
["fset", "fsplit", "flabel"].forEach(id => $(id).addEventListener("change", renderList));
$("fq").addEventListener("input", renderList);
renderList();
</script></body></html>
"""


def main() -> None:
    groups = load()
    data = json.dumps(groups, ensure_ascii=False).replace("</", "<\\/")
    OUT.write_text(PAGE.replace("__DATA__", data), encoding="utf-8")
    n = sum(len(g["examples"]) for g in groups)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(groups)} tasks/sessions, {n} examples, "
          f"{OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
