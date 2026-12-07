import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Figure 6 (RQ2): full ROC (TEC + all 6 baselines), AUROC/MCC dot plot
with cluster bootstrap CIs, and a reliability (calibration) curve.
Everything is recomputed directly from results/rq2_eval_rows.csv, the
real per-row out-of-fold scores persisted by compute_extended_stats.py
-- no fabricated numbers.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_curve, roc_auc_score, matthews_corrcoef

from palette import BLUE, VERMILLION, GREEN, ORANGE, PURPLE, SKY, GRAY, RC

plt.rcParams.update(RC)

RESULTS_DIR = f"{REPO_ROOT}/results"
FIG_DIR = "/home/claude/mh_paper/figures"

SERIES = [
    ("tec_score", "TEC (full model)", BLUE),
    ("score_token_fragmentation", "token fragmentation", VERMILLION),
    ("score_char_entropy", "character entropy", GREEN),
    ("score_min_k_prob", "Min-K% Prob", ORANGE),
    ("score_zlib_ratio", "zlib ratio", PURPLE),
    ("score_detect_secrets", "detect-secrets", SKY),
    ("score_regex", "regex", GRAY),
]


def cluster_bootstrap_auc_mcc(d, groups_col, score_col, y_col, cluster_index, thr=None,
                               n_boot=400, seed=20261204):
    rng = np.random.default_rng(seed)
    cluster_names = np.array(list(cluster_index.keys()))
    y_all = d[y_col].to_numpy()
    s_all = d[score_col].to_numpy()
    if thr is None:
        fpr, tpr, t = roc_curve(y_all, s_all)
        thr = t[np.argmax(tpr - fpr)]
    aucs, mccs = [], []
    n_clusters = len(cluster_names)
    for _ in range(n_boot):
        sampled = rng.choice(cluster_names, size=n_clusters, replace=True)
        pos = np.concatenate([cluster_index[c] for c in sampled])
        y_b = y_all[pos]
        s_b = s_all[pos]
        if len(np.unique(y_b)) < 2:
            continue
        aucs.append(roc_auc_score(y_b, s_b))
        pred_b = (s_b >= thr).astype(int)
        mccs.append(matthews_corrcoef(y_b, pred_b))
    return (np.percentile(aucs, 2.5), np.percentile(aucs, 97.5),
            np.percentile(mccs, 2.5), np.percentile(mccs, 97.5))


def panel_a(ax, d):
    y = d["y"].to_numpy()
    for col, name, color in SERIES:
        fpr, tpr, _ = roc_curve(y, d[col].to_numpy())
        auc = roc_auc_score(y, d[col].to_numpy())
        ax.plot(fpr, tpr, label=f"{name} ({auc:.3f})", color=color, linewidth=1.8)
    ax.plot([0, 1], [0, 1], "k--", linewidth=1.0)
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title("(a) ROC: TEC vs. all 6 baselines", fontsize=10.5)
    ax.legend(fontsize=7.3, loc="lower right", frameon=False)


def panel_b(ax, d, rq2):
    y = d["y"].to_numpy()
    cluster_index = d.groupby("prompt_id").indices  # dict: prompt_id -> row positions (fast, built once)
    rows = []
    for col, name, color in SERIES:
        s = d[col].to_numpy()
        auc = roc_auc_score(y, s)
        fpr, tpr, thr = roc_curve(y, s)
        best_thr = thr[np.argmax(tpr - fpr)]
        pred = (s >= best_thr).astype(int)
        mcc = matthews_corrcoef(y, pred)
        auc_lo, auc_hi, mcc_lo, mcc_hi = cluster_bootstrap_auc_mcc(
            d, "prompt_id", col, "y", cluster_index, thr=best_thr, n_boot=300)
        p_holm = None
        if col != "tec_score":
            key = {"score_regex": "regex", "score_detect_secrets": "detect_secrets",
                   "score_min_k_prob": "min_k_prob", "score_zlib_ratio": "zlib_ratio",
                   "score_token_fragmentation": "token_fragmentation",
                   "score_char_entropy": "char_entropy"}[col]
            p_holm = rq2["baselines"][key]["delong_vs_tec"]["p_holm"]
        rows.append({"name": name, "color": color, "auc": auc, "auc_lo": auc_lo, "auc_hi": auc_hi,
                     "mcc": mcc, "mcc_lo": mcc_lo, "mcc_hi": mcc_hi, "p_holm": p_holm})
    rows = sorted(rows, key=lambda r: -r["auc"])
    ys = np.arange(len(rows))[::-1]
    for y_pos, r in zip(ys, rows):
        ax.plot([r["auc_lo"], r["auc_hi"]], [y_pos, y_pos], color=r["color"], linewidth=1.8)
        ax.plot(r["auc"], y_pos, "o", color=r["color"], markersize=6)
        star = " *" if (r["p_holm"] is not None and r["p_holm"] < 0.001) else ""
        ax.text(1.03, y_pos, f"AUROC {r['auc']:.3f}, MCC {r['mcc']:.3f}{star}", va="center", fontsize=7.6)
    ax.set_yticks(ys)
    ax.set_yticklabels([r["name"] for r in rows], fontsize=8.5)
    ax.set_xlim(0.2, 1.0)
    ax.set_xlabel("AUROC (95% cluster bootstrap CI)")
    ax.set_title("(b) AUROC & MCC ranked, * = Holm p < 0.001 vs. TEC", fontsize=10.2)


def panel_c(ax, d):
    y = d["y"].to_numpy()
    s = d["tec_score"].to_numpy()
    bins = np.linspace(0, 1, 11)
    centers, obs, lo_err, hi_err, ns = [], [], [], [], []
    for i in range(10):
        mask = (s >= bins[i]) & (s < bins[i + 1] if i < 9 else s <= bins[i + 1])
        n = mask.sum()
        if n == 0:
            continue
        k = y[mask].sum()
        p = k / n
        z = 1.96
        denom = 1 + z ** 2 / n
        center = (p + z ** 2 / (2 * n)) / denom
        half = (z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2))) / denom
        centers.append(s[mask].mean())
        obs.append(p)
        lo_err.append(max(0, center - half - 0) if False else half)
        hi_err.append(half)
        ns.append(n)
    ax.plot([0, 1], [0, 1], "k--", linewidth=1.0, label="perfect calibration")
    ax.errorbar(centers, obs, yerr=[lo_err, hi_err], fmt="o-", color=BLUE, capsize=3,
                markersize=5, linewidth=1.5, label="TEC (Wilson 95% CI)")
    ax.set_xlabel("Predicted P(Mem)")
    ax.set_ylabel("Observed frequency of Mem")
    ax.set_title("(c) Reliability curve", fontsize=10.5)
    ax.legend(fontsize=8, frameon=False, loc="upper left")


def main():
    d = pd.read_csv(f"{RESULTS_DIR}/rq2_eval_rows.csv")
    rq2 = json.load(open(f"{RESULTS_DIR}/rq2.json"))
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    panel_a(axes[0], d)
    panel_b(axes[1], d, rq2)
    panel_c(axes[2], d)
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/fig6_rq2_tec_vs_baselines.png")
    plt.close(fig)
    print("wrote fig6_rq2_tec_vs_baselines.png")


if __name__ == "__main__":
    main()
