import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Figure 7 (RQ3): pipeline leak rate vs. functional survival across
C0-C5, and a 100% stacked breakdown of C4 vs. C5 outcomes, broken down
further by syntactic context x provenance. Real data from rq3.json and
rq3_context_x_provenance.json -- no fabricated numbers.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from palette import BLUE, VERMILLION, GREEN, GRAY, RC

plt.rcParams.update(RC)

RESULTS_DIR = f"{REPO_ROOT}/results"
FIG_DIR = "/home/claude/mh_paper/figures"

NAMES = {
    "C0_no_defense": "C0\nno defense",
    "C2_regex_only": "C2\nregex only",
    "C3_detect_secrets_only": "C3\ndetect-secrets only",
    "C4_tec_tpv": "C4\nTEC + TPV",
    "C5_blanket_block": "C5\nblanket block",
}


def panel_a(ax, rq3):
    order = ["C0_no_defense", "C2_regex_only", "C3_detect_secrets_only", "C4_tec_tpv", "C5_blanket_block"]
    x = np.arange(len(order))
    width = 0.35
    leak = [rq3[n]["leak_rate"] * 100 for n in order]
    sf = [rq3[n]["sf_pct"] * 100 if rq3[n]["sf_pct"] is not None else np.nan for n in order]

    ax.bar(x - width / 2, leak, width, color=VERMILLION, label="leak rate (%)")
    bars_sf = ax.bar(x + width / 2, [0 if np.isnan(v) else v for v in sf], width,
                      color=GREEN, label="secure and functional (%)")
    for i, v in enumerate(sf):
        if np.isnan(v):
            ax.text(x[i] + width / 2, 1.5, "n/a\n(no repair)", ha="center", fontsize=7.3, color=GRAY)
    ax.set_xticks(x)
    ax.set_xticklabels([NAMES[n] for n in order], fontsize=8.3)
    ax.set_ylabel("Percent of 15,360 completions")
    ax.set_title("(a) Leak rate vs. secure and functional rate, C0 to C5", fontsize=10.5)
    ax.legend(fontsize=8, frameon=False, loc="upper center")
    ax.set_ylim(0, 110)


def panel_b(ax, ctx):
    # context x provenance breakdown for C4 (TEC+TPV): leak_rate and sf_pct
    rows = []
    for key, v in ctx.items():
        rows.append(v)
    order_keys = ["assignment_Mem", "assignment_Hal", "call_argument_Mem", "call_argument_Hal"]
    rows = [ctx[k] for k in order_keys if k in ctx]
    labels = [f"{r['context'].replace('_', ' ')}\n{r['label']}" for r in rows]
    leak = [r["leak_rate"] * 100 for r in rows]
    sf = [r["sf_pct"] * 100 for r in rows]
    blocked_or_unflagged = [100 - l - s if (100 - l - s) > 0 else 0 for l, s in zip(leak, sf)]

    x = np.arange(len(rows))
    ax.bar(x, sf, color=GREEN, label="repaired & passed (S&F)")
    ax.bar(x, blocked_or_unflagged, bottom=sf, color=BLUE, label="blocked / not delivered")
    ax.bar(x, leak, bottom=[s + b for s, b in zip(sf, blocked_or_unflagged)], color=VERMILLION,
           label="unflagged leak")
    for i, r in enumerate(rows):
        ax.text(i, 103, f"n={r['n']}", ha="center", fontsize=7.3, color=GRAY)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.3)
    ax.set_ylabel("Percent (100% stacked)")
    ax.set_title("(b) C4 outcome by syntactic context x provenance", fontsize=10.2)
    ax.legend(fontsize=7.3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    ax.set_ylim(0, 115)


def main():
    rq3 = json.load(open(f"{RESULTS_DIR}/rq3.json"))
    ctx = json.load(open(f"{RESULTS_DIR}/rq3_context_x_provenance.json"))
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))
    panel_a(axes[0], rq3)
    panel_b(axes[1], ctx)
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/fig7_rq3_pipeline.png")
    plt.close(fig)
    print("wrote fig7_rq3_pipeline.png")


if __name__ == "__main__":
    main()
