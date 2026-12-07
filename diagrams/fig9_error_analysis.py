import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Figure 9 (error analysis): confusion matrix, drivers of false
negatives, and P(Mem) score distributions by outcome, all at TEC's
operating threshold. Real data from results/error_analysis.json and
error_analysis_score_dist.json -- no fabricated numbers.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from palette import BLUE, VERMILLION, GREEN, ORANGE, GRAY, RC

plt.rcParams.update(RC)

RESULTS_DIR = f"{REPO_ROOT}/results"
FIG_DIR = "/home/claude/mh_paper/figures"


def panel_a(ax, ea):
    c = ea["confusion"]
    tp, fn, fp, tn = c["TP"], c["FN"], c["FP"], c["TN"]
    mat = np.array([[tp, fn], [fp, tn]], dtype=float)
    row_sums = mat.sum(axis=1, keepdims=True)
    pct = mat / row_sums * 100

    ax.imshow(pct, cmap="Blues", vmin=0, vmax=100)
    labels = [["TP", "FN"], ["FP", "TN"]]
    counts = [[tp, fn], [fp, tn]]
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{labels[i][j]} = {counts[i][j]}\n{pct[i, j]:.1f}%",
                    ha="center", va="center", fontsize=10,
                    color="white" if pct[i, j] > 55 else "black")
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Pred: Mem", "Pred: Hal"])
    ax.set_yticks([0, 1]); ax.set_yticklabels(["True: Mem", "True: Hal"])
    ax.set_title(f"(a) Confusion matrix, n={c['n']}, tau={c['threshold']:.3f}", fontsize=10.3)


def panel_b(ax, ea):
    temp_n = ea["fn_by_temperature_n"]
    temp_order = sorted(temp_n.keys(), key=lambda k: -temp_n[k])
    temp_labels = {"0.8": "T=0.8", "0.2": "T=0.2", "1.0": "greedy"}

    dup_n = ea["fn_by_dup_level_n"]
    dup_order = sorted(dup_n.keys(), key=lambda k: -dup_n[k])
    dup_labels = {"0.0": "0 copies\n(control)", "1.0": "1 copy", "10.0": "10 copies", "100.0": "100 copies"}

    n_total = ea["confusion"]["FN"]
    rows_t = [(temp_labels.get(k, k), temp_n[k], temp_n[k] / n_total * 100) for k in temp_order]
    rows_d = [(dup_labels.get(k, k), dup_n[k], dup_n[k] / n_total * 100) for k in dup_order]

    y_t = np.arange(len(rows_t))
    y_d = np.arange(len(rows_d)) + len(rows_t) + 1

    ax.barh(y_t, [r[2] for r in rows_t], color=VERMILLION)
    ax.barh(y_d, [r[2] for r in rows_d], color=ORANGE)
    for y, r in zip(list(y_t) + list(y_d), rows_t + rows_d):
        ax.text(r[2] + 1.5, y, f"{r[2]:.1f}% (n={r[1]})", va="center", fontsize=7.8)
    ax.set_yticks(list(y_t) + list(y_d))
    ax.set_yticklabels([r[0] for r in rows_t] + [r[0] for r in rows_d], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Share of false negatives (%)")
    ax.set_title(f"(b) Drivers of false negatives (n={n_total})", fontsize=10.3)
    ax.set_xlim(0, 95)


def panel_c(ax, score_dist):
    order = ["TP", "FN", "FP", "TN"]
    colors = [BLUE, VERMILLION, ORANGE, GREEN]
    data = [score_dist[k] for k in order]
    parts = ax.violinplot(data, showmedians=True, widths=0.8)
    for pc, c in zip(parts["bodies"], colors):
        pc.set_facecolor(c)
        pc.set_alpha(0.55)
    for key in ("cmedians", "cbars", "cmins", "cmaxes"):
        if key in parts:
            parts[key].set_color(GRAY)
    ax.axhline(0.6539715805815302, color=GRAY, linestyle="--", linewidth=1.2,
               label="operating threshold (0.654)")
    ax.set_xticks(range(1, len(order) + 1))
    ax.set_xticklabels([f"{o}\n(n={len(score_dist[o])})" for o in order], fontsize=8.5)
    ax.set_ylabel("TEC score P(Mem)")
    ax.set_title("(c) Score distribution by outcome", fontsize=10.5)
    ax.legend(fontsize=7.8, frameon=False, loc="center left")


def main():
    ea = json.load(open(f"{RESULTS_DIR}/error_analysis.json"))
    score_dist = json.load(open(f"{RESULTS_DIR}/error_analysis_score_dist.json"))
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6))
    panel_a(axes[0], ea)
    panel_b(axes[1], ea)
    panel_c(axes[2], score_dist)
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/fig9_error_analysis.png")
    plt.close(fig)
    print("wrote fig9_error_analysis.png")


if __name__ == "__main__":
    main()
