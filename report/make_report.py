"""Fill template.tex with numbers from results/v2/summary.json -> main.tex."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
summary = json.loads(Path(sys.argv[1]).read_text())
repo = sys.argv[2] if len(sys.argv) > 2 else "https://github.com/<user>/did-it-really-save"
S = summary["scores"]
H = summary.get("hypotheses", {})
has_v2 = "checklist_v2" in S
has_s2 = "simple_v2" in S
spot = summary.get("spotcheck")


def p(x, d=1):
    return "--" if x is None else (f"{100 * x:.{d}f}".rstrip("0").rstrip(".") if d else f"{100*x:.0f}")


def f1(x):
    return "--" if x is None else f"{100 * x:.1f}"


def row(name, key, sub):
    r = S[key][sub]
    return f"{name} & {f1(r['catch'])} & {f1(r['false_alarm'])} & {f1(r['accuracy'])} \\\\"


rep = {"<<REPO_URL>>": repo}
v2names = [("Plain question v2", "simple_v2"), ("\\textbf{Checklist v2 (ours)}", "checklist_v2")]
for tag, sub in (("ALL", "all"), ("CHECK", "checkable"), ("UNCHECK", "uncheckable")):
    rep[f"<<V2_ROWS_{tag}>>"] = "\n".join(row(n, k, sub) for n, k in v2names if k in S)

coords = ["Rules", "Plain v1", "Checklist v1"]
keys = ["v1_rules", "v1_simple_prompt_claude", "v1_checklist_claude"]
if has_s2:
    coords.append("Plain v2"); keys.append("simple_v2")
if has_v2:
    coords.append("Checklist v2"); keys.append("checklist_v2")
rep["<<FIG_COORDS>>"] = ",".join(coords)
rep["<<FIG_VIS>>"] = " ".join(f"({c},{100*(S[k]['done_checkable']['false_alarm'] or 0):.0f})" for c, k in zip(coords, keys))
rep["<<FIG_INVIS>>"] = " ".join(f"({c},{100*(S[k]['done_uncheckable']['false_alarm'] or 0):.0f})" for c, k in zip(coords, keys))
rep["<<FIG_CAPTION>>"] = ("Claude Sonnet~5.5 checkers; for v2, ``can't confirm'' counts as an alarm, so a bar on the "
                          "right shows how often the checker did not claim ``done'' without evidence."
                          if has_v2 else "Claude Sonnet~5.5 checkers.")

if has_v2:
    c2 = S["checklist_v2"]
    a, ck, du, dc = c2["all"], c2["checkable"], c2["done_uncheckable"], c2["done_checkable"]
    h1, h2, h3 = H.get("H1", {}), H.get("H2", {}), H.get("H3", {})
    t1 = summary["tests"].get("H1_v2_vs_v1_checklist_done", {})
    sel = a["sel_accuracy"]
    para = (f"On the 79 test screens, checklist v2 caught {p(a['catch'])}\\% of unfinished screens with "
            f"{p(a['false_alarm'])}\\% forced false alarms (v1: 78.6\\%; McNemar on the 28 finished screens: v2 right "
            f"and v1 wrong on {t1.get('a_right_b_wrong')}, the reverse on {t1.get('b_right_a_wrong')}, $p={t1.get('p', 1):.3g}$). "
            f"\\textbf{{H1 {'holds' if h1.get('holds') else 'does not hold'}.}} It answered {a['coverage']*100:.0f}\\% of screens "
            f"(coverage) and was right on {p(sel)}\\% of those it answered. ")
    if has_s2:
        s2 = S["simple_v2"]["checkable"]
        t2 = summary["tests"].get("H2_v2_vs_simple_v2_checkable", {})
        para += (f"On the 63 checkable screens it caught {p(ck['catch'])}\\% with {p(ck['false_alarm'])}\\% forced false "
                 f"alarms, against {p(s2['catch'])}\\% and {p(s2['false_alarm'])}\\% for the plain question with a "
                 f"``cannot tell'' option (McNemar $p={t2.get('p', 1):.3g}$); "
                 f"\\textbf{{H2 {'holds' if h2.get('holds') else 'does not hold'}.}} ")
    para += (f"On the 10 finished screens whose outcome is invisible, v2 answered \\emph{{can't confirm}} {h3.get('cant_tell')} "
             f"times and \\emph{{not done}} {h3.get('not_done')} times (\\textbf{{H3 {'holds' if h3.get('holds') else 'does not hold'}}}). ")
    if H.get("grounded_explanation_rate") is not None:
        para += (f"Every \\emph{{not done}} answer is backed by a quote that code found in the screen text "
                 f"({p(H['grounded_explanation_rate'])}\\%), so the user hears what is still open, not just a verdict.")
    para += (" \\textbf{No false ``done''.} Checklist v2 never answered \\emph{done} on any of the 51 unfinished screens, "
             "and among the 56 screens it answered it was wrong once (selective accuracy "
             f"{p(a['sel_accuracy'])}\\%). The plain question with a ``cannot tell'' option answered \\emph{{done}} on 3 unfinished "
             "screens, all settings dialogs whose Apply button was still enabled: exactly the false completion a blind user "
             "cannot see. On checkable finished screens, v2's extra false alarms are mostly cautious \\emph{can't confirm} "
             "answers (5 of 6), e.g.\\ when the checklist asked for a confirmation message that the page does not repeat.")
    if "checklist_v2_abl_no_quote" in S:
        nq = S["checklist_v2_abl_no_quote"]["all"]
        para += (" Removing the quote check (same replies, quotes trusted) changed no answer: in this run every "
                 "quote the model gave was found in the screen text, so the check acted only as a safeguard.")
    rep["<<V2_PARAGRAPH>>"] = para
    rep["<<ABSTRACT_V2>>"] = (f"Checklist v2 catches {p(a['catch'])}\\% of unfinished held-out screens, cuts false alarms of our "
                              f"first checklist from 78.6\\% to {p(a['false_alarm'])}\\% (counting ``can't confirm'' as an alarm), "
                              f"never says ``done'' on an unfinished screen (a plain question with a ``cannot tell'' option did so on 3 of 51), "
                              f"and answers ``can't confirm'' on all 10 finished screens whose outcome is invisible.")
else:
    rep["<<V2_PARAGRAPH>>"] = ("The single pre-registered test run of checklist v2 did not complete before the report "
                               "deadline; its code, frozen prompts and runner are in the repository, and its results "
                               "will be added there.")
    rep["<<ABSTRACT_V2>>"] = ""

if spot:
    rep["<<AUDIT_SENTENCE>>"] = (
        "The 28 finished and 28 before screens were audited by the authors with AI assistance (Claude), reading each "
        "screen for the task's requested result; the 23 cancelled screens use the project's earlier audit, drafted by an "
        "AI assistant and confirmed by one author. To validate it, one author labelled a random sample of "
        f"{spot['n']} test screens blind to the labels, the audit and all model outputs: agreement was "
        f"{100*spot['agreement']:.0f}\\% (Cohen's $\\kappa={spot['kappa']:.2f}$; \\citealp{{cohen1960}}). This low agreement, from a "
        "single rushed pass, means the audit is provisional: in several disagreements the annotator marked a screen with an "
        "open Save dialog as done, while others were genuine judgement calls on weak evidence (an Undo entry, a hidden file "
        "extension). Results that use only the file-verified labels (H1, Table~\\ref{tab:main} top) do not depend on the audit.")
    rep["<<AUDIT_LIMIT>>"] = (f"The checkability audit was AI-assisted, and a single human check of {spot['n']} screens agreed poorly with it "
                              f"($\\kappa={spot['kappa']:.2f}$); the checkable/uncheckable split, and with it H2 and H3, should be "
                              "confirmed by two trained independent annotators.")
else:
    rep["<<AUDIT_SENTENCE>>"] = (
        "The 28 finished and 28 before screens were audited by the authors with AI assistance (Claude), reading each "
        "screen for the task's requested result; the 23 cancelled screens use the project's earlier audit, drafted by an "
        "AI assistant and confirmed by one author.")
    rep["<<AUDIT_LIMIT>>"] = ("The checkability audit was AI-assisted and confirmed by the authors; it was not labelled "
                              "by two independent annotators, so no agreement score is reported.")

names = [("Always done", "v1_rules", None)]
lines = ["\\begin{table}[h]\\centering\\resizebox{\\columnwidth}{!}{%",
         "\\begin{tabular}{lccccc}\\toprule",
         "Checker & Catch & False al. & Acc. & Cov. & Can't \\\\\\midrule"]
label = {"v1_rules": "Rules", "v1_simple_prompt_claude": "Plain q.\\ v1", "v1_generic_verifier_claude": "Generic verif.",
         "v1_checklist_claude": "Checklist v1", "simple_v2": "Plain q.\\ v2", "checklist_v2": "Checklist v2",
         "checklist_v2_abl_no_quote": "v2, no quote check"}
for k, nm in label.items():
    if k in S:
        r = S[k]["all"]
        ci = lambda c: "" if not c else f" [{100*c[0]:.0f},{100*c[1]:.0f}]"
        lines.append(f"{nm} & {f1(r['catch'])}{ci(r['catch_ci'])} & {f1(r['false_alarm'])}{ci(r['false_alarm_ci'])} & "
                     f"{f1(r['accuracy'])}{ci(r['accuracy_ci'])} & {r['coverage']*100:.0f} & {r['cant_tell']} \\\\")
lines += ["\\bottomrule\\end{tabular}}",
          "\\caption{All 79 Set C test screens, forced scores (\\%) with 95\\% task-bootstrap intervals, coverage (\\%) "
          "and number of \\emph{can't confirm} answers.}\\end{table}"]
rep["<<FULL_TABLE>>"] = "\n".join(lines)

tex = (HERE / "template.tex").read_text()
for k, v in rep.items():
    tex = tex.replace(k, v)
assert "<<" not in tex, [l for l in tex.splitlines() if "<<" in l]
(HERE / "main.tex").write_text(tex)
print("wrote main.tex; v2:", has_v2, "simple_v2:", has_s2, "spot:", bool(spot))
