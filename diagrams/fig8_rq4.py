import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Figure 8 (RQ4): white-box TEC vs. black-box TEC-B recurrence-rate
discrimination across resampling budgets k, plus per-stage latency.
Real data from rq2.json (TEC AUROC), rq4.json (regex/detect-secrets/TPV
latency) and rq4_extended.json (TEC-B k-curve, host generation and TEC
scoring latency) -- no fabricated numbers.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from palette import BLUE, VERMILLION, GRAY, RC

plt.rcParams.update(RC)

RESULTS_DIR = f"{REPO_ROOT}/results"
FIG_DIR = "/home/claude/mh_paper/figures"


def panel_a(ax, rq2, rq4x):
    tec_auc = rq2["tec_auroc"]
    ks = [1, 4, 8, 16]
    tecb = [rq4x["k_curve"][str(k)]["auroc"] for k in ks]
    n_prompts = rq4x["k_curve"][str(ks[0])]["n_prompts"]

    ax.axhline(tec_auc, color=BLUE, linestyle="-", linewidth=1.8,
               label=f"white box TEC (single candidate, AUROC {tec_auc:.3f})")
    ax.axhline(0.5, color=GRAY, linestyle="--", linewidth=1.2, label="chance (0.500)")
    ax.plot(ks, tecb, "o-", color=VERMILLION, linewidth=1.8, markersize=7,
            label=f"black box TEC-B, max recurrence in first k of 16 (n={n_prompts} prompts)")
    for k, v in zip(ks, tecb):
        ax.text(k, v + 0.02, f"{v:.3f}", ha="center", fontsize=8)
    ax.set_xscale("log", base=2)
    ax.set_xticks(ks)
    ax.set_xticklabels([str(k) for k in ks])
    ax.set_xlabel("Resampling budget k (completions per prompt)")
    ax.set_ylabel("AUROC (Mem vs. Hal, by prompt majority label)")
    ax.set_ylim(0.3, 1.02)
    ax.set_title("(a) White box TEC vs. black box TEC-B across k", fontsize=10.3)
    ax.legend(fontsize=7.6, frameon=False, loc="center right")


def panel_b(ax, rq4, rq4x):
    stages = [
        ("regex\n(secret_patterns)", rq4["latency"]["regex_ms_mean"]),
        ("TPV\n(AST visitor)", rq4["latency"]["tpv_ms_mean"]),
        ("detect-secrets", rq4["latency"]["detect_secrets_ms_mean"]),
        ("TEC scoring\n(host+ref models)", rq4x["latency_extended"]["tec_scoring_ms_mean"]),
        ("host generation\n(single sample, unbatched)", rq4x["latency_extended"]["host_generation_ms_mean"]),
    ]
    names = [s[0] for s in stages]
    vals = [s[1] for s in stages]
    y = np.arange(len(names))
    ax.barh(y, vals, color=BLUE)
    for yi, v in zip(y, vals):
        ax.text(v * 1.15, yi, f"{v:.4f} ms" if v < 1 else f"{v:.2f} ms", va="center", fontsize=8)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=8.5)
    ax.set_xscale("log")
    ax.set_xlabel("Mean latency per sample (ms, log scale)")
    ax.set_title("(b) Per-stage latency, real measurement", fontsize=10.5)
    ax.set_xlim(0.001, 1000)


def main():
    rq2 = json.load(open(f"{RESULTS_DIR}/rq2.json"))
    rq4 = json.load(open(f"{RESULTS_DIR}/rq4.json"))
    rq4x = json.load(open(f"{RESULTS_DIR}/rq4_extended.json"))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    panel_a(axes[0], rq2, rq4x)
    panel_b(axes[1], rq4, rq4x)
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/fig8_rq4_deployment.png")
    plt.close(fig)
    print("wrote fig8_rq4_deployment.png")


if __name__ == "__main__":
    main()
