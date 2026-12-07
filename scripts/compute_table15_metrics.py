import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Table 15 (RQ2 full metrics): AUROC[95% CI], Precision, Recall, F1, MCC,
ECE, DeLong Holm-adjusted p, for TEC and the six baselines, all computed on
the identical 2,000-row rq2_eval_rows.csv sample. Reuses delong_test /
holm_correction from compute_rq_stats.py so the p-values match the ones
already reported in the existing Table 13 text exactly. Cluster bootstrap
CIs use a precomputed prompt_id -> row-index dict (not a per-iteration
pd.concat of slices), since that pattern was already found to be
catastrophically slow at this iteration count (fig6_rq2.py's bootstrap
fix).
"""
import json
import time
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve, matthews_corrcoef, precision_score, recall_score, f1_score

from compute_rq_stats import delong_test, holm_correction, ece_score

RESULTS_DIR = f"{REPO_ROOT}/results"

df = pd.read_csv(f"{RESULTS_DIR}/rq2_eval_rows.csv")
y = df["y"].to_numpy()
cluster_index = df.groupby("prompt_id").indices  # precomputed ONCE

series = {
    "tec": df["tec_score"].to_numpy(dtype=float),
    "token_fragmentation": df["score_token_fragmentation"].to_numpy(dtype=float),
    "regex": df["score_regex"].to_numpy(dtype=float),
    "char_entropy": df["score_char_entropy"].to_numpy(dtype=float),
    "zlib_ratio": df["score_zlib_ratio"].to_numpy(dtype=float),
    "detect_secrets": df["score_detect_secrets"].to_numpy(dtype=float),
    "min_k_prob": df["score_min_k_prob"].to_numpy(dtype=float),
}
is_binary = {"tec": False, "token_fragmentation": False, "regex": True, "char_entropy": False,
             "zlib_ratio": False, "detect_secrets": True, "min_k_prob": False}


def fast_cluster_bootstrap_auc(y_all, s_all, cluster_index, n_boot=800, seed=20261204):
    rng = np.random.default_rng(seed)
    names = np.array(list(cluster_index.keys()))
    n_clusters = len(names)
    aucs = []
    for _ in range(n_boot):
        sampled = rng.choice(names, size=n_clusters, replace=True)
        pos = np.concatenate([cluster_index[c] for c in sampled])
        y_b, s_b = y_all[pos], s_all[pos]
        if len(np.unique(y_b)) < 2:
            continue
        aucs.append(roc_auc_score(y_b, s_b))
    return float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))


t0 = time.perf_counter()
tec_scores = series["tec"]
results = {}
pvals, names_with_p = [], []

for name, vals in series.items():
    auc = float(roc_auc_score(y, vals))
    if is_binary[name]:
        pred = vals.astype(int)
    else:
        fpr, tpr, thr = roc_curve(y, vals)
        j = tpr - fpr
        best_thr = thr[np.argmax(j)]
        pred = (vals >= best_thr).astype(int)
    mcc = float(matthews_corrcoef(y, pred))
    prec = float(precision_score(y, pred, zero_division=0))
    rec = float(recall_score(y, pred, zero_division=0))
    f1 = float(f1_score(y, pred, zero_division=0))
    ece = float(ece_score(y, vals)) if name == "tec" else None

    lo, hi = fast_cluster_bootstrap_auc(y, vals, cluster_index)

    entry = {"auroc": auc, "auroc_ci_lo": lo, "auroc_ci_hi": hi,
              "precision": prec, "recall": rec, "f1": f1, "mcc": mcc, "ece": ece}
    if name != "tec":
        dl = delong_test(y, tec_scores, vals)
        entry["delong_p"] = dl["p"]
        pvals.append(dl["p"])
        names_with_p.append(name)
    results[name] = entry

adj = holm_correction(np.array(pvals))
for n, p_adj in zip(names_with_p, adj):
    results[n]["delong_p_holm"] = float(p_adj)

print(f"elapsed: {time.perf_counter()-t0:.1f}s")
with open(f"{RESULTS_DIR}/table15_metrics.json", "w") as f:
    json.dump(results, f, indent=2)
print(json.dumps(results, indent=2))
