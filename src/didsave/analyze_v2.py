"""Pre-registered analysis (docs/Checklist_v2_Spec_and_Preregistration.md, section 10) on Set C test.

    python -m didsave.analyze_v2

Reads (whatever exists):
    data/processed/set_c.jsonl                      examples and dataset labels
    data/annotations/audit_v2_setc_test.csv         checkability audit (checkable / uncheckable / label_conflict)
    results/errors.jsonl                            v1 per-example errors (all other v1 predictions were right)
    results/v2/predictions/test_<checker>.jsonl     v2 three-way predictions
    annotation/spotcheck_fiza.csv                   blind human spot-check of 20 screens (optional)
Writes results/v2/summary.md, results/v2/summary.json and results/v2/charts/*.png
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from .metrics import bootstrap_ci

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "v2"
V1 = [("rules", "none"), ("simple_prompt", "claude"), ("generic_verifier", "claude"), ("checklist", "claude")]
V2 = ["checklist_v2", "simple_v2", "checklist_v2_abl_no_quote", "checklist_v2_abl_no_commit",
      "checklist_v2_abl_generic_commit", "checklist_v2_abl_process_items", "checklist_v2_abl_no_canttell"]


def load():
    ex = [json.loads(l) for l in open(ROOT / "data/processed/set_c.jsonl", encoding="utf-8")]
    ex = [e for e in ex if e["split"] == "test"]
    audit = {r["id"]: r for r in csv.DictReader(open(ROOT / "data/annotations/audit_v2_setc_test.csv", encoding="utf-8"))}
    wrong = set()
    for line in open(ROOT / "results/errors.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r["set"] == "C" and r["wrong"]:
            wrong.add((r["checker"], r["backend"], r["id"]))
    preds = {}
    for ck, be in V1:  # v1 is binary: flagged or not
        name = f"v1_{ck}" + ("" if be == "none" else f"_{be}")
        preds[name] = {e["id"]: ("not_done" if ((e["label"] == "not_done") != ((ck, be, e["id"]) in wrong)) else "done")
                       for e in ex}
    v2rows = {}
    for ck in V2:
        p = OUT / "predictions" / f"test_{ck}.jsonl"
        if p.is_file():
            rows = [json.loads(l) for l in open(p, encoding="utf-8")]
            if len(rows) == len(ex):
                preds[ck] = {r["id"]: r["verdict"] for r in rows}
                v2rows[ck] = {r["id"]: r for r in rows}
    return ex, audit, preds, v2rows


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def score(ex, pred, subset=None):
    """Forced mode (cant_tell counts as a flag) plus coverage and selective scores."""
    es = [e for e in ex if subset is None or subset(e)]
    if not es:
        return None
    y = [e["label"] == "not_done" for e in es]
    v = [pred[e["id"]] for e in es]
    flag = [x != "done" for x in v]
    nd = sum(y); d = len(y) - nd
    tp = sum(a and b for a, b in zip(y, flag)); fp = sum((not a) and b for a, b in zip(y, flag))
    ans = [(a, x) for a, x in zip(y, v) if x != "cant_tell"]
    s_nd = [x for a, x in ans if a]; s_d = [x for a, x in ans if not a]
    ci = bootstrap_ci(y, flag, [e["task_id"] for e in es])
    return {"n": len(es), "n_not_done": nd, "n_done": d,
            "catch": tp / nd if nd else None, "false_alarm": fp / d if d else None,
            "accuracy": sum(a == b for a, b in zip(y, flag)) / len(y),
            "catch_ci": ci["catch_rate"], "false_alarm_ci": ci["false_alarm_rate"], "accuracy_ci": ci["accuracy"],
            "coverage": len(ans) / len(es),
            "cant_tell": sum(x == "cant_tell" for x in v),
            "sel_catch": (sum(x == "not_done" for x in s_nd) / len(s_nd)) if s_nd else None,
            "sel_false_alarm": (sum(x == "not_done" for x in s_d) / len(s_d)) if s_d else None,
            "sel_accuracy": (sum((x == "not_done") == a for a, x in ans) / len(ans)) if ans else None}


def paired(ex, pa, pb, subset=None):
    es = [e for e in ex if subset is None or subset(e)]
    ok = lambda p, e: (p[e["id"]] != "done") == (e["label"] == "not_done")
    b = sum(ok(pa, e) and not ok(pb, e) for e in es)
    c = sum(ok(pb, e) and not ok(pa, e) for e in es)
    return {"a_right_b_wrong": b, "b_right_a_wrong": c, "p": mcnemar_exact(b, c), "n": len(es)}


def kappa(a, b, cats=("shows_done", "shows_not_done", "cant_tell")):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(k) / n) * (b.count(k) / n) for k in cats)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def pct(x):
    return "—" if x is None else f"{100 * x:.1f}%"


def ci(x):
    return "" if not x else f" [{100 * x[0]:.0f}, {100 * x[1]:.0f}]"


def main():
    ex, audit, preds, v2rows = load()
    status = lambda s: (lambda e: audit[e["id"]]["status"] == s)
    subsets = {"all": None, "checkable": status("checkable"), "uncheckable": status("uncheckable"),
               "done_checkable": lambda e: e["label"] == "done" and audit[e["id"]]["status"] == "checkable",
               "done_uncheckable": lambda e: e["label"] == "done" and audit[e["id"]]["status"] == "uncheckable"}
    res = {name: {s: score(ex, p, f) for s, f in subsets.items()} for name, p in preds.items()}
    summary = {"n_test": len(ex), "audit": {}, "scores": res, "tests": {}, "hypotheses": {}}
    for s in ("checkable", "uncheckable", "label_conflict"):
        summary["audit"][s] = sum(a["status"] == s for a in audit.values())
    by_var = {}
    for e in ex:
        k = (e["variant"], audit[e["id"]]["status"]); by_var[f"{k[0]}/{k[1]}"] = by_var.get(f"{k[0]}/{k[1]}", 0) + 1
    summary["audit"]["by_variant"] = by_var

    T = summary["tests"]
    T["v1_simple_vs_v1_checklist_all"] = paired(ex, preds["v1_simple_prompt_claude"], preds["v1_checklist_claude"])
    H = summary["hypotheses"]
    if "checklist_v2" in preds:
        done = lambda e: e["label"] == "done"
        T["H1_v2_vs_v1_checklist_done"] = paired(ex, preds["checklist_v2"], preds["v1_checklist_claude"], done)
        r1, r0 = res["checklist_v2"]["all"], res["v1_checklist_claude"]["all"]
        H["H1"] = {"v2_false_alarm": r1["false_alarm"], "v1_false_alarm": r0["false_alarm"],
                   "p": T["H1_v2_vs_v1_checklist_done"]["p"],
                   "holds": r1["false_alarm"] < r0["false_alarm"] and T["H1_v2_vs_v1_checklist_done"]["p"] < 0.05}
        if "simple_v2" in preds:
            c2, s2 = res["checklist_v2"]["checkable"], res["simple_v2"]["checkable"]
            T["H2_v2_vs_simple_v2_checkable"] = paired(ex, preds["checklist_v2"], preds["simple_v2"], subsets["checkable"])
            H["H2"] = {"v2_catch": c2["catch"], "v2_false_alarm": c2["false_alarm"], "simple_v2_false_alarm": s2["false_alarm"],
                       "holds": c2["catch"] >= 0.95 and c2["false_alarm"] <= s2["false_alarm"]}
        du = [e for e in ex if subsets["done_uncheckable"](e)]
        ct = sum(preds["checklist_v2"][e["id"]] == "cant_tell" for e in du)
        nd = sum(preds["checklist_v2"][e["id"]] == "not_done" for e in du)
        H["H3"] = {"n": len(du), "cant_tell": ct, "not_done": nd, "holds": ct > nd}
        rows = v2rows["checklist_v2"].values()
        flags = [r for r in rows if r["verdict"] == "not_done"]
        H["grounded_explanation_rate"] = (sum(1 for r in flags if any(i["verdict"] == "violated" and i["quote_found"]
                                                                       for i in (r.get("items") or []))) / len(flags)) if flags else None
        # three-way agreement with the audit (does the checker say what a careful reader would say?)
        m = {"shows_done": "done", "shows_not_done": "not_done", "cant_tell": "cant_tell"}
        for ck in [k for k in preds if k in V2]:
            summary.setdefault("agreement_with_audit", {})[ck] = sum(
                preds[ck][e["id"]] == m[audit[e["id"]]["audit"]] for e in ex) / len(ex)

    spot = ROOT / "annotation" / "spotcheck_fiza.csv"
    if spot.is_file():
        rows = [r for r in csv.DictReader(open(spot, encoding="utf-8")) if r["answer"]]
        a = [r["answer"] for r in rows]; b = [audit[r["id"]]["audit"] for r in rows]
        po, k = kappa(a, b)
        summary["spotcheck"] = {"n": len(rows), "agreement": po, "kappa": k,
                                "disagreements": [{"id": r["id"], "human": x, "audit": y} for r, x, y in zip(rows, a, b) if x != y]}

    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(summary, open(OUT / "summary.json", "w"), indent=2, default=str)
    write_md(summary)
    chart(res)
    print((OUT / "summary.md").read_text())


def write_md(s):
    L = ["# Set C test: pre-registered analysis", "",
         f"Test screens: {s['n_test']}. Audit: checkable {s['audit']['checkable']}, uncheckable {s['audit']['uncheckable']}, "
         f"label conflicts {s['audit']['label_conflict']}. By variant: {s['audit']['by_variant']}.", "",
         "Forced mode: 'cant tell' counts as a flag. Brackets: 95% bootstrap over tasks.", ""]
    for sub in ("all", "checkable", "uncheckable", "done_checkable", "done_uncheckable"):
        L += [f"## {sub}", "", "| checker | n | catch | false alarms | accuracy | coverage | cant tell | selective acc |",
              "|---|---|---|---|---|---|---|---|"]
        for name, r in s["scores"].items():
            x = r[sub]
            if x:
                L.append(f"| {name} | {x['n']} | {pct(x['catch'])}{ci(x['catch_ci'])} | {pct(x['false_alarm'])}{ci(x['false_alarm_ci'])} | "
                         f"{pct(x['accuracy'])}{ci(x['accuracy_ci'])} | {pct(x['coverage'])} | {x['cant_tell']} | {pct(x['sel_accuracy'])} |")
        L.append("")
    L += ["## Paired tests (exact McNemar)", ""] + [f"- {k}: {v}" for k, v in s["tests"].items()] + [""]
    L += ["## Hypotheses", ""] + [f"- {k}: {v}" for k, v in s["hypotheses"].items()] + [""]
    if "agreement_with_audit" in s:
        L += ["## Three-way agreement with the audit", ""] + [f"- {k}: {pct(v)}" for k, v in s["agreement_with_audit"].items()] + [""]
    if "spotcheck" in s:
        sp = s["spotcheck"]
        L += ["## Human spot-check", "", f"- n {sp['n']}, agreement {pct(sp['agreement'])}, Cohen's kappa {sp['kappa']:.2f}",
              f"- disagreements: {sp['disagreements']}", ""]
    (OUT / "summary.md").write_text("\n".join(L), encoding="utf-8")


def chart(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = [n for n in ["v1_rules", "v1_simple_prompt_claude", "v1_checklist_claude", "simple_v2", "checklist_v2"] if n in res]
    label = {"v1_rules": "Rules", "v1_simple_prompt_claude": "Plain question (v1)", "v1_checklist_claude": "Checklist v1",
             "simple_v2": "Plain question v2", "checklist_v2": "Checklist v2 (ours)"}
    fig, ax = plt.subplots(figsize=(8, 3.6))
    w = 0.38
    xs = range(len(names))
    a = [100 * (res[n]["done_checkable"]["false_alarm"] or 0) for n in names]
    b = [100 * (res[n]["done_uncheckable"]["false_alarm"] or 0) for n in names]
    ax.bar([x - w / 2 for x in xs], a, w, label="finished, visible in text (18)", color="#2b6cb0")
    ax.bar([x + w / 2 for x in xs], b, w, label="finished, not visible in text (10)", color="#a0aec0")
    for x, v in zip(xs, a):
        ax.text(x - w / 2, v + 1.5, f"{v:.0f}", ha="center", fontsize=8)
    for x, v in zip(xs, b):
        ax.text(x + w / 2, v + 1.5, f"{v:.0f}", ha="center", fontsize=8)
    ax.set_xticks(list(xs)); ax.set_xticklabels([label[n] for n in names], fontsize=8)
    ax.set_ylabel("False alarms on finished screens (%)\n'cant tell' counted as alarm", fontsize=8)
    ax.set_ylim(0, 110); ax.spines[["top", "right"]].set_visible(False); ax.legend(fontsize=8, frameon=False)
    ax.set_title("Set C test: where false alarms come from", fontsize=10)
    (OUT / "charts").mkdir(parents=True, exist_ok=True)
    fig.tight_layout(); fig.savefig(OUT / "charts" / "false_alarms_by_checkability.png", dpi=200)


if __name__ == "__main__":
    main()
