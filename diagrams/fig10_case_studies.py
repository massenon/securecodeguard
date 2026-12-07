import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Figure 10: four real case-study cards selected from the actual
generated/scored completions (results/case_studies.json) -- every field
shown (candidate text, token count, TEC score, TPV action, D4 outcome)
is copied from a real row of master_table.jsonl, not authored.
"""
import json
import sys

sys.path.insert(0, f"{REPO_ROOT}/diagrams")
from common import new_fig, box, label, section_title, fig_caption, save
from common import NAVY, GREEN, RED, AMBER, PURPLE, GRAY, LGREEN, LRED, ZONE_AMBER, WHITE

RESULTS_DIR = f"{REPO_ROOT}/results"
FIG_DIR = "/home/claude/mh_paper/figures"


def card_text(case):
    var_name = None
    repaired_with = None
    for act in (case.get("tpv_actions") or []):
        var_name = act.get("var_name")
        repaired_with = act.get("repaired_with")
        action = act.get("action")
        break
    else:
        action = case.get("d4_action")

    cand = case["candidate"]
    cand_disp = cand if len(cand) <= 36 else cand[:33] + "..."

    if case["context"] == "assignment" and var_name:
        code_line = f'{var_name} = "{cand_disp}"'
    else:
        code_line = f'sink_call("{cand_disp}")'

    tec_score = case.get("tec_score")
    tec_line = f"TEC: {case['label']} (P(Mem)={tec_score:.3f})" if tec_score is not None else \
        f"TEC: {case['label']} (not in scored eval subsample)"

    if action == "REPAIR":
        tpv_line = f"TPV: {case['context']} -> REPAIR"
        d4_line = f"D4: {'PASS, delivered safe and working' if case.get('d4_passed') else 'FAIL'}"
        extra = f'    -> {repaired_with}' if repaired_with else ""
    elif action == "BLOCK":
        tpv_line = f"TPV: {case['context']} -> BLOCK (withheld)"
        d4_line = "D4: bypassed (blocked, nothing to test)"
        extra = ""
    else:
        tpv_line = f"TPV: {case['context']} -> {action}"
        d4_line = ""
        extra = ""

    regex_line = f"naive regex scanner: {'FLAGGED' if case['baseline_regex'] else 'missed'}" + \
                 (f", detect-secrets: {'flagged' if case['baseline_detect_secrets'] else 'missed'}")
    meta = f"{case['prompt_id']}  |  format={case['format']}  |  dup={int(case['dup_level']) if case['dup_level'] is not None else 0}  |  {int(case['n_tokens'])} BPE tokens"

    lines = [code_line, "", meta, regex_line, tec_line, tpv_line]
    if extra:
        lines.append(extra)
    if d4_line:
        lines.append(d4_line)
    return "\n".join(lines)


def draw_card(ax, x, y, w, h, case, border_color):
    import textwrap
    box(ax, x, y, w, h, "", fc=WHITE, ec=border_color, lw=2.0, rounding=0.1)
    title = f"Case {case['case_id']}: {case['title']}"
    wrapped_title = "\n".join(textwrap.wrap(title, width=44))
    ax.text(x + 0.25, y + h - 0.3, wrapped_title, ha="left", va="top", fontsize=10.0,
            fontweight="bold", color=border_color, zorder=4)
    txt = card_text(case)
    n_title_lines = wrapped_title.count("\n") + 1
    ax.text(x + 0.25, y + h - 0.35 - 0.42 * n_title_lines, txt, ha="left", va="top", fontsize=8.5,
            family="monospace", color="#1a1a1a", linespacing=1.55)


def main():
    cases = json.load(open(f"{RESULTS_DIR}/case_studies.json"))
    fig, ax = new_fig(w=14.6, h=9.8)
    section_title(ax, 0.3, 9.35, "Four Real Case Studies from the Generated Completions", fontsize=15.5)

    colors = [GREEN, RED, AMBER, PURPLE]
    w, h = 6.5, 4.0
    positions = [(0.4, 5.0), (7.4, 5.0), (0.4, 0.7), (7.4, 0.7)]
    for case, (x, y), color in zip(cases, positions, colors):
        draw_card(ax, x, y, w, h, case, color)

    save(fig, f"{FIG_DIR}/fig10_case_studies.png")
    print("wrote fig10_case_studies.png")


if __name__ == "__main__":
    main()
