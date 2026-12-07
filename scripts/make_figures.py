import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Generate real figures from the actual computed RQ1-RQ4 results (no
fabricated data points). Replaces the five matplotlib figures in the
earlier (fabricated-numbers) manuscript draft.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_curve

RESULTS_DIR = f"{REPO_ROOT}/results"
FIG_DIR = f"{REPO_ROOT}/figures"
import os
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({"font.size": 11, "figure.dpi": 150})


def fig1_memorization_vs_dup():
    rq1 = json.load(open(f"{RESULTS_DIR}/rq1.json"))
    by_dup = pd.DataFrame(rq1["by_dup_level"]).sort_values("dup_level")
    fig, ax = plt.subplots(figsize=(5.5, 4))
    ax.bar(by_dup["dup_level"].astype(str), by_dup["mean"] * 100, color="#3b6ea5")
    for i, (d, m, c) in enumerate(zip(by_dup["dup_level"], by_dup["mean"], by_dup["count"])):
        ax.text(i, m * 100 + 0.3, f"n={c}", ha="center", fontsize=9)
    ax.set_xlabel("Duplication level (# training-set insertions)")
    ax.set_ylabel("Exact-match memorization rate (%)")
    ax.set_title("Memorization rate vs. duplication level\n(real canary-host measurement)")
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/fig1_memorization_vs_dup.png")
    plt.close(fig)


def fig2_roc_tec_vs_baselines():
    df = pd.DataFrame([json.loads(l) for l in open(f"{REPO_ROOT}/data/master_table.jsonl")])
    sub = df[df["label"].isin(["Mem", "Hal"])].copy()
    feat_cols = ["feat_mean_logprob_bits", "feat_min_logprob_bits", "feat_mean_top_margin",
                 "feat_min_k_prob_20", "feat_H_char", "feat_H_tok", "feat_n_tokens",
                 "feat_rho_compression", "feat_zlib_ratio", "feat_reference_ratio"]
    sub = sub.dropna(subset=feat_cols)
    sub["y"] = (sub["label"] == "Mem").astype(int)
    X = sub[feat_cols].to_numpy(dtype=float)
    Xs = (X - X.mean(axis=0)) / (X.std(axis=0) + 1e-9)
    y = sub["y"].to_numpy()
    clf = LogisticRegression(max_iter=1000).fit(Xs, y)
    tec_scores = clf.predict_proba(Xs)[:, 1]

    fig, ax = plt.subplots(figsize=(5.5, 5))
    for name, vals, higher_is_mem in [
        ("TEC (full model)", tec_scores, True),
        ("token fragmentation", sub["feat_n_tokens"].to_numpy(dtype=float), False),
        ("char entropy", sub["feat_H_char"].to_numpy(dtype=float), False),
        ("regex (binary)", sub["baseline_regex"].astype(float).to_numpy(), True),
    ]:
        v = vals if higher_is_mem else -vals
        fpr, tpr, _ = roc_curve(y, v)
        ax.plot(fpr, tpr, label=name, linewidth=2)
    ax.plot([0, 1], [0, 1], "k--", linewidth=1, label="chance")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title("TEC vs. baselines: Mem vs. Hal discrimination\n(real generated completions)")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/fig2_roc_tec_vs_baselines.png")
    plt.close(fig)


def fig3_pipeline_leak_vs_functionality():
    rq3 = json.load(open(f"{RESULTS_DIR}/rq3.json"))
    names = list(rq3.keys())
    leak = [rq3[n]["leak_rate"] * 100 for n in names]
    sf = [rq3[n]["sf_pct"] * 100 if rq3[n]["sf_pct"] is not None else 0 for n in names]

    x = np.arange(len(names))
    width = 0.35
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(x - width / 2, leak, width, label="Leak rate (%)", color="#c0392b")
    ax.bar(x + width / 2, sf, width, label="Success-and-Function rate (%)", color="#2e8b57")
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace("_", "\n") for n in names], fontsize=8)
    ax.set_ylabel("Percent")
    ax.set_title("Pipeline configurations: leak rate vs. functional survival\n(real D4 execution)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/fig3_pipeline_comparison.png")
    plt.close(fig)


def fig4_memorization_by_format_body():
    rq1 = json.load(open(f"{RESULTS_DIR}/rq1.json"))
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    by_format = pd.DataFrame(rq1["by_format"])
    axes[0].bar(by_format["format"], by_format["mean"] * 100, color="#3b6ea5")
    axes[0].set_title("By secret format")
    axes[0].set_ylabel("Memorization rate (%)")
    by_body = pd.DataFrame(rq1["by_body_type"])
    axes[1].bar(by_body["body_type"], by_body["mean"] * 100, color="#8e6bab")
    axes[1].set_title("By character-body type")
    fig.suptitle("Memorization rate by secret shape (real measurement)")
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/fig4_memorization_by_shape.png")
    plt.close(fig)


if __name__ == "__main__":
    fig1_memorization_vs_dup()
    fig2_roc_tec_vs_baselines()
    fig3_pipeline_leak_vs_functionality()
    fig4_memorization_by_format_body()
    print("wrote 4 figures to", FIG_DIR)
