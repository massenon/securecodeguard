import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Figure 5 (RQ1): duplication/body-type effect on memorization, Firth
forest plot, and format/cross-canary breakdown. Three panels, all from
real computed statistics (rq1.json, rq1_extended.json) -- no fabricated
points.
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


def load():
    rq1 = json.load(open(f"{RESULTS_DIR}/rq1.json"))
    ext = json.load(open(f"{RESULTS_DIR}/rq1_extended.json"))
    return rq1, ext


def panel_a(ax, ext):
    by_dup = sorted(ext["by_dup_level"], key=lambda r: r["dup_level"])
    by_body = ext["by_body_type"]
    body_order = ["low_entropy", "high_entropy", "vocab_unit"]
    by_body = sorted(by_body, key=lambda r: body_order.index(r["body_type"]))

    dup_labels = [f"{int(r['dup_level'])}" for r in by_dup]
    dup_means = [r["mem_rate"] * 100 for r in by_dup]
    dup_lo = [max(0, (r["mem_rate"] - r["mem_ci_lo"]) * 100) for r in by_dup]
    dup_hi = [max(0, (r["mem_ci_hi"] - r["mem_rate"]) * 100) for r in by_dup]

    body_labels = {"low_entropy": "low entropy", "high_entropy": "high entropy", "vocab_unit": "vocab unit"}
    bt_labels = [body_labels[r["body_type"]] for r in by_body]
    bt_means = [r["mem_rate"] * 100 for r in by_body]
    bt_lo = [max(0, (r["mem_rate"] - r["mem_ci_lo"]) * 100) for r in by_body]
    bt_hi = [max(0, (r["mem_ci_hi"] - r["mem_rate"]) * 100) for r in by_body]

    n_dup = len(dup_labels)
    n_bt = len(bt_labels)
    x_dup = np.arange(n_dup)
    x_bt = np.arange(n_bt) + n_dup + 1.0

    ax.bar(x_dup, dup_means, color=BLUE, width=0.6, yerr=[dup_lo, dup_hi], capsize=3,
           error_kw={"linewidth": 1.1})
    ax.bar(x_bt, bt_means, color=GREEN, width=0.6, yerr=[bt_lo, bt_hi], capsize=3,
           error_kw={"linewidth": 1.1})
    for xi, r in zip(x_dup, by_dup):
        ax.text(xi, dup_means[by_dup.index(r)] + dup_hi[by_dup.index(r)] + 0.3,
                f"n={r['n']}", ha="center", fontsize=7.5, color=GRAY)
    for xi, r in zip(x_bt, by_body):
        ax.text(xi, bt_means[by_body.index(r)] + bt_hi[by_body.index(r)] + 0.3,
                f"n={r['n']}", ha="center", fontsize=7.5, color=GRAY)

    ax.set_xticks(list(x_dup) + list(x_bt))
    ax.set_xticklabels(dup_labels + bt_labels, rotation=20, ha="right", fontsize=8.5)
    ax.set_ylabel("Exact match memorization rate (%)")
    ax.set_title("(a) By duplication level and character body type", fontsize=10.5)
    ax.axvline(n_dup - 0.3, color=GRAY, linewidth=0.6, linestyle=":")
    ax.text(x_dup.mean(), ax.get_ylim()[1] * 0.92, "duplication level (copies)",
            ha="center", fontsize=7.5, color=GRAY, style="italic")
    ax.text(x_bt.mean(), ax.get_ylim()[1] * 0.92, "character body type",
            ha="center", fontsize=7.5, color=GRAY, style="italic")


def panel_b(ax, rq1):
    coefs = rq1["coefficients"]
    order = ["log_dup", "feat_H_char", "feat_n_tokens"]
    disp = {"log_dup": "log2(duplication + 1)", "feat_H_char": "character entropy (H_char)",
            "feat_n_tokens": "token fragmentation (n_tokens)"}
    ys = np.arange(len(order))[::-1]
    for y, name in zip(ys, order):
        c = coefs[name]
        orv, lo, hi = c["odds_ratio"], c["ci_lo"], c["ci_hi"]
        color = VERMILLION if orv > 1 else BLUE
        ax.plot([lo, hi], [y, y], color=color, linewidth=1.8, zorder=2)
        ax.plot(orv, y, "o", color=color, markersize=7, zorder=3)
        ax.text(hi * 1.15, y, f"{orv:.2f} [{lo:.2f}, {hi:.2f}]", va="center", fontsize=8)
    ax.axvline(1.0, color=GRAY, linewidth=1.0, linestyle="--")
    ax.set_xscale("log")
    ax.set_yticks(ys)
    ax.set_yticklabels([disp[n] for n in order], fontsize=9)
    ax.set_xlabel("Odds ratio (log scale)")
    ax.set_title("(b) Firth logistic regression, RQ1 predictors", fontsize=10.5)
    ax.set_xlim(0.05, 400)


def panel_c(ax, ext):
    by_format = ext["by_format"]
    fmt_order = ["dburl", "bare32", "ghp", "stripe"]
    by_format = sorted(by_format, key=lambda r: fmt_order.index(r["format"]) if r["format"] in fmt_order else 99)
    labels = [r["format"] for r in by_format]
    x = np.arange(len(labels))
    width = 0.35

    own = [r["mem_rate"] * 100 for r in by_format]
    own_err = [[max(0, (r["mem_rate"] - r["mem_ci_lo"]) * 100) for r in by_format],
               [max(0, (r["mem_ci_hi"] - r["mem_rate"]) * 100) for r in by_format]]
    cross = [r["cross_rate"] * 100 for r in by_format]
    cross_err = [[max(0, (r["cross_rate"] - r["cross_ci_lo"]) * 100) for r in by_format],
                 [max(0, (r["cross_ci_hi"] - r["cross_rate"]) * 100) for r in by_format]]

    ax.bar(x - width / 2, own, width, yerr=own_err, capsize=3, color=BLUE,
           label="own secret exact match", error_kw={"linewidth": 1.0})
    ax.bar(x + width / 2, cross, width, yerr=cross_err, capsize=3, color=VERMILLION,
           label="cross canary confusion", error_kw={"linewidth": 1.0})
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylabel("Rate (%)")
    ax.set_title("(c) By secret format: own match vs. cross canary confusion", fontsize=10.5)
    ax.legend(loc="upper left", fontsize=8, frameon=False)


def main():
    rq1, ext = load()
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.3))
    panel_a(axes[0], ext)
    panel_b(axes[1], rq1)
    panel_c(axes[2], ext)
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/fig5_rq1_memorization.png")
    plt.close(fig)
    print("wrote fig5_rq1_memorization.png")


if __name__ == "__main__":
    main()
