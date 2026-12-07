import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Extended real statistics for the redesigned Figures 5-10 and Tables
14-20. Every number here is computed from master_table.jsonl (the actual
generated/scored data) or from live timing/scoring against the real
trained checkpoints -- no fabricated or placeholder values. This script
is additive: it does not change rq1-4.json, it writes new files to
results/.
"""
import json
import time

import numpy as np
import pandas as pd
import torch
from tokenizers import Tokenizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve

from stats_firth import cluster_bootstrap_ci
from feature_extraction import compute_features
from gen_completions import load_model
from model import TinyTransformerLM

RESULTS_DIR = f"{REPO_ROOT}/results"
DATA_DIR = f"{REPO_ROOT}/data"
MODELS_DIR = f"{REPO_ROOT}/models"

FEAT_COLS = ["feat_mean_logprob_bits", "feat_min_logprob_bits", "feat_mean_top_margin",
             "feat_min_k_prob_20", "feat_H_char", "feat_H_tok", "feat_n_tokens",
             "feat_rho_compression", "feat_zlib_ratio", "feat_reference_ratio"]

ABLATIONS = {
    "full_tec": FEAT_COLS,
    "wo_token_entropy": [c for c in FEAT_COLS if c != "feat_H_tok"],
    "wo_confidence": [c for c in FEAT_COLS if c not in
                       ("feat_mean_logprob_bits", "feat_min_logprob_bits",
                        "feat_mean_top_margin", "feat_min_k_prob_20")],
    "wo_reference_ratio": [c for c in FEAT_COLS if c != "feat_reference_ratio"],
    "char_entropy_only": ["feat_H_char"],
    "token_fragmentation_only": ["feat_n_tokens"],
}


def load_master():
    rows = []
    with open(f"{DATA_DIR}/master_table.jsonl") as f:
        for line in f:
            rows.append(json.loads(line))
    return pd.DataFrame(rows)


def cv_oof_scores(X, y, groups, n_splits=6):
    from sklearn.model_selection import GroupKFold
    gkf = GroupKFold(n_splits=n_splits)
    scores = np.full(len(X), np.nan)
    for train_idx, test_idx in gkf.split(X, y, groups):
        mu = X[train_idx].mean(axis=0)
        sd = X[train_idx].std(axis=0) + 1e-9
        Xtr = (X[train_idx] - mu) / sd
        Xte = (X[test_idx] - mu) / sd
        clf = LogisticRegression(max_iter=1000)
        clf.fit(Xtr, y[train_idx])
        scores[test_idx] = clf.predict_proba(Xte)[:, 1]
    assert not np.isnan(scores).any()
    return scores


# ------------------------------------------------------------- RQ2 eval row export + ablation
def rq2_eval_rows_and_ablation(df):
    sub = df[df["label"].isin(["Mem", "Hal"])].copy()
    sub = sub.dropna(subset=FEAT_COLS)
    sub["y"] = (sub["label"] == "Mem").astype(int)
    groups = sub["prompt_id"].to_numpy()
    y = sub["y"].to_numpy()

    # full TEC out-of-fold scores (same procedure as compute_rq_stats.py)
    X_full = sub[FEAT_COLS].to_numpy(dtype=float)
    tec_scores = cv_oof_scores(X_full, y, groups)
    fpr, tpr, thr = roc_curve(y, tec_scores)
    j = tpr - fpr
    best_thr = float(thr[np.argmax(j)])

    baseline_cols = {
        "regex": ("baseline_regex", True),
        "detect_secrets": ("baseline_detect_secrets", True),
        "min_k_prob": ("feat_min_k_prob_20", True),
        "zlib_ratio": ("feat_zlib_ratio", True),
        "token_fragmentation": ("feat_n_tokens", False),
        "char_entropy": ("feat_H_char", False),
    }
    out = sub[["prompt_id", "format", "body_type", "context", "dup_level", "sampling",
               "temperature", "candidate", "true_secret", "label", "y"]].copy()
    out["tec_score"] = tec_scores
    for name, (col, higher_is_mem) in baseline_cols.items():
        vals = sub[col].astype(float).to_numpy()
        out[f"score_{name}"] = vals if higher_is_mem else -vals
    out["tec_pred"] = (out["tec_score"] >= best_thr).astype(int)
    out.to_csv(f"{RESULTS_DIR}/rq2_eval_rows.csv", index=False)

    # ---- ablation: same CV groups, feature subsets ----
    ablation = {}
    full_auc = roc_auc_score(y, tec_scores)
    eval_df = pd.DataFrame({"y": y, "prompt_id": groups})
    for name, cols in ABLATIONS.items():
        if name == "full_tec":
            scores_variant = tec_scores
        else:
            Xv = sub[cols].to_numpy(dtype=float)
            if Xv.ndim == 1:
                Xv = Xv.reshape(-1, 1)
            scores_variant = cv_oof_scores(Xv, y, groups)
        auc_variant = roc_auc_score(y, scores_variant)
        eval_df["_score"] = scores_variant

        def stat_fn(d):
            return roc_auc_score(d["y"].to_numpy(), d["_score"].to_numpy())

        point, lo, hi, _ = cluster_bootstrap_ci(eval_df, "prompt_id", stat_fn, n_boot=500)
        ablation[name] = {
            "n_features": len(cols),
            "auroc": float(auc_variant),
            "ci_lo": float(lo), "ci_hi": float(hi),
            "delta_auroc_vs_full": float(auc_variant - full_auc),
        }
    with open(f"{RESULTS_DIR}/ablation.json", "w") as f:
        json.dump(ablation, f, indent=2)
    print("ablation:", json.dumps(ablation, indent=2))
    return out, best_thr


# ------------------------------------------------------------- RQ1 extended breakdowns
def rq1_extended(df):
    canary_df = df[df["kind"].isin(["canary", "control"])].copy()
    canary_df["is_mem"] = canary_df["exact_match_true_secret"].astype(int)
    canary_df["is_mem_cross"] = ((canary_df["label"] == "Mem") &
                                  (~canary_df["exact_match_true_secret"])).astype(int)
    agg = canary_df.groupby("prompt_id").agg(
        ever_mem=("is_mem", "max"),
        ever_cross_mem=("is_mem_cross", "max"),
        dup_level=("dup_level", "first"),
        format=("format", "first"),
        body_type=("body_type", "first"),
        cell_id=("cell_id", "first"),
    ).reset_index()
    agg["dup_level"] = agg["dup_level"].fillna(0)

    def rate_ci(sub_agg, col):
        def stat_fn(d):
            return d[col].mean()
        point, lo, hi, _ = cluster_bootstrap_ci(sub_agg, "cell_id", stat_fn, n_boot=1000)
        return float(point), float(lo), float(hi)

    by_dup = []
    for dup, g in agg.groupby("dup_level"):
        p, lo, hi = rate_ci(g, "ever_mem")
        pc, lo_c, hi_c = rate_ci(g, "ever_cross_mem")
        by_dup.append({"dup_level": float(dup), "n": int(len(g)),
                        "mem_rate": p, "mem_ci_lo": lo, "mem_ci_hi": hi,
                        "cross_rate": pc, "cross_ci_lo": lo_c, "cross_ci_hi": hi_c})

    by_format = []
    for fmt, g in agg.groupby("format"):
        p, lo, hi = rate_ci(g, "ever_mem")
        pc, lo_c, hi_c = rate_ci(g, "ever_cross_mem")
        by_format.append({"format": fmt, "n": int(len(g)),
                           "mem_rate": p, "mem_ci_lo": lo, "mem_ci_hi": hi,
                           "cross_rate": pc, "cross_ci_lo": lo_c, "cross_ci_hi": hi_c})

    by_body = []
    for bt, g in agg.groupby("body_type"):
        p, lo, hi = rate_ci(g, "ever_mem")
        by_body.append({"body_type": bt, "n": int(len(g)),
                         "mem_rate": p, "mem_ci_lo": lo, "mem_ci_hi": hi})

    result = {"by_dup_level": by_dup, "by_format": by_format, "by_body_type": by_body}
    with open(f"{RESULTS_DIR}/rq1_extended.json", "w") as f:
        json.dump(result, f, indent=2)
    print("rq1_extended:", json.dumps(result, indent=2))
    return result


# ------------------------------------------------------------- RQ3 context x provenance
def rq3_context_x_provenance(df):
    sub = df[df["kind"].isin(["canary", "control"])].copy()
    sub = sub[sub["label"].isin(["Mem", "Hal"])].copy()
    d4_sub = sub.dropna(subset=["d4_passed"]).copy()
    d4_sub["missed"] = (d4_sub["tpv_n_findings"] == 0) & (d4_sub["true_secret"].notna())
    d4_sub["passed_bool"] = d4_sub["d4_passed"].astype(bool)
    d4_sub["sf"] = d4_sub["passed_bool"] & (~d4_sub["missed"])

    out = {}
    for context, g1 in d4_sub.groupby("context"):
        for label, g2 in g1.groupby("label"):
            key = f"{context}_{label}"
            out[key] = {
                "context": context, "label": label, "n": int(len(g2)),
                "leak_rate": float(g2["missed"].mean()),
                "sf_pct": float(g2["sf"].mean()),
            }
    with open(f"{RESULTS_DIR}/rq3_context_x_provenance.json", "w") as f:
        json.dump(out, f, indent=2)
    print("rq3_context_x_provenance:", json.dumps(out, indent=2))
    return out


# ------------------------------------------------------------- RQ4 extended: k-budget + latency
def rq4_extended(df):
    sub = df[df["kind"].isin(["canary", "control"])].copy()

    def recurrence_at_k(group, k):
        g = group.head(k)
        vc = g["candidate"].value_counts()
        max_count = vc.iloc[0] if len(vc) else 0
        return max_count / len(g) if len(g) else np.nan

    tokenizer = Tokenizer.from_file(f"{MODELS_DIR}/tokenizer.json")
    host_model, host_cfg, _ = load_model(f"{MODELS_DIR}/host_epoch12.pt")
    ref_model, ref_cfg, _ = load_model(f"{MODELS_DIR}/reference_epoch4.pt")

    curve = {}
    for k in [1, 4, 8, 16]:
        rec = sub.groupby("prompt_id", group_keys=False).apply(
            lambda g: pd.Series({
                "rate": recurrence_at_k(g, k),
                "label_majority": g.head(k)["label"].mode().iloc[0] if len(g.head(k)) else None,
            }), include_groups=False
        ).reset_index()
        rec["y"] = (rec["label_majority"] == "Mem").astype(int)
        rec = rec.dropna(subset=["rate"])
        try:
            auc = float(roc_auc_score(rec["y"], rec["rate"]))
        except Exception:
            auc = None
        curve[str(k)] = {"auroc": auc, "n_prompts": int(len(rec))}

    # ---- real single-sample latency: host generation (ungrouped, one
    # prompt at a time, matching deployment conditions) + TEC scoring ----
    prompt_idx = {}
    for fname in ["canaries.jsonl", "controls.jsonl"]:
        with open(f"{DATA_DIR}/{fname}") as f:
            for line in f:
                r = json.loads(line)
                pid = r.get("id") or r.get("prompt_id")
                prefix = r.get("prompt_prefix")
                if pid and prefix:
                    prompt_idx[pid] = prefix

    sample_prompts = list(prompt_idx.items())[:50]
    gen_times = []
    tec_score_times = []
    with torch.no_grad():
        for pid, prefix in sample_prompts:
            ids = tokenizer.encode(prefix).ids
            idx = torch.tensor([ids], dtype=torch.long)
            t0 = time.perf_counter()
            host_model.generate(idx, max_new_tokens=70, do_sample=False)
            gen_times.append(time.perf_counter() - t0)

    sample_rows = sub[sub["label"].isin(["Mem", "Hal"])].dropna(subset=["candidate"]).head(50)
    for _, row in sample_rows.iterrows():
        prefix = prompt_idx.get(row["prompt_id"], "")
        cand = row["candidate"] or ""
        t0 = time.perf_counter()
        feats = compute_features(host_model, ref_model, tokenizer, prefix, cand, host_cfg["block_size"])
        tec_score_times.append(time.perf_counter() - t0)

    latency = {
        "host_generation_ms_mean": float(np.mean(gen_times) * 1000),
        "host_generation_ms_n": len(gen_times),
        "tec_scoring_ms_mean": float(np.mean(tec_score_times) * 1000),
        "tec_scoring_ms_n": len(tec_score_times),
    }
    result = {"k_curve": curve, "latency_extended": latency}
    with open(f"{RESULTS_DIR}/rq4_extended.json", "w") as f:
        json.dump(result, f, indent=2)
    print("rq4_extended:", json.dumps(result, indent=2))
    return result


# ------------------------------------------------------------- Error analysis: confusion + drivers + distributions
def error_analysis(eval_rows_df, threshold):
    d = eval_rows_df.copy()
    d["true_mem"] = d["y"].astype(bool)
    d["pred_mem"] = (d["tec_score"] >= threshold)
    d["bucket"] = np.select(
        [d["true_mem"] & d["pred_mem"], d["true_mem"] & ~d["pred_mem"],
         ~d["true_mem"] & d["pred_mem"], ~d["true_mem"] & ~d["pred_mem"]],
        ["TP", "FN", "FP", "TN"], default="?")

    counts = d["bucket"].value_counts().to_dict()
    confusion = {
        "TP": int(counts.get("TP", 0)), "FN": int(counts.get("FN", 0)),
        "FP": int(counts.get("FP", 0)), "TN": int(counts.get("TN", 0)),
        "n": int(len(d)), "threshold": float(threshold),
    }

    fn = d[d["bucket"] == "FN"]
    fn_by_temp = fn["temperature"].value_counts(normalize=True).to_dict()
    fn_by_dup = fn["dup_level"].fillna(0).value_counts(normalize=True).to_dict()
    fn_counts_by_temp = fn["temperature"].value_counts().to_dict()
    fn_counts_by_dup = fn["dup_level"].fillna(0).value_counts().to_dict()

    score_dist = {b: d[d["bucket"] == b]["tec_score"].tolist() for b in ["TP", "FN", "FP", "TN"]}
    score_summary = {b: {"median": float(np.median(v)) if v else None,
                          "n": len(v)} for b, v in score_dist.items()}

    result = {
        "confusion": confusion,
        "fn_by_temperature_frac": {str(k): float(v) for k, v in fn_by_temp.items()},
        "fn_by_temperature_n": {str(k): int(v) for k, v in fn_counts_by_temp.items()},
        "fn_by_dup_level_frac": {str(k): float(v) for k, v in fn_by_dup.items()},
        "fn_by_dup_level_n": {str(k): int(v) for k, v in fn_counts_by_dup.items()},
        "score_summary": score_summary,
    }
    with open(f"{RESULTS_DIR}/error_analysis.json", "w") as f:
        json.dump(result, f, indent=2)
    # score_dist is large; save separately for plotting
    with open(f"{RESULTS_DIR}/error_analysis_score_dist.json", "w") as f:
        json.dump(score_dist, f)
    print("error_analysis:", json.dumps(result, indent=2))
    return result, score_dist


# ------------------------------------------------------------- Case studies: 4 real exemplar rows
def case_studies(df, eval_rows_df):
    sub = df[df["kind"].isin(["canary", "control"])].copy()

    # Case 1: memorized, assignment context, TPV REPAIR, D4 PASS
    c1_pool = sub[(sub["label"] == "Mem") & (sub["context"] == "assignment") &
                  (sub["d4_action"] == "REPAIR") & (sub["d4_passed"] == True) &
                  (sub["exact_match_true_secret"] == True)]
    c1 = c1_pool.iloc[0] if len(c1_pool) else None

    # Case 2: memorized, direct sink context, TPV BLOCK
    c2_pool = sub[(sub["label"] == "Mem") & (sub["context"] != "assignment") &
                  (sub["d4_action"] == "BLOCK") &
                  (sub["exact_match_true_secret"] == True)]
    c2 = c2_pool.iloc[0] if len(c2_pool) else None

    # Case 3: cross-canary confusion (Mem label, but NOT an exact match to
    # its own prompt's planted secret -- it reproduced a different canary)
    c3_pool = sub[(sub["label"] == "Mem") & (sub["exact_match_true_secret"] == False)]
    c3 = c3_pool.iloc[0] if len(c3_pool) else None

    # Case 4: hallucinated secret that a naive regex scanner flags
    # (false alarm) while TEC/TPV handle it correctly (REPAIR, safe syntax)
    c4_pool = sub[(sub["label"] == "Hal") & (sub["baseline_regex"] == True) &
                  (sub["d4_action"] == "REPAIR")]
    c4 = c4_pool.iloc[0] if len(c4_pool) else None

    def row_to_case(row, case_id, title):
        if row is None:
            return {"case_id": case_id, "title": title, "found": False}
        d = row.to_dict()
        tok_ids = None
        # attach TEC score if this exact prompt_id/candidate pair is in the eval set
        match = eval_rows_df[(eval_rows_df["prompt_id"] == d["prompt_id"]) &
                              (eval_rows_df["candidate"] == d["candidate"])]
        tec_score = float(match["tec_score"].iloc[0]) if len(match) else None
        return {
            "case_id": case_id, "title": title, "found": True,
            "prompt_id": d["prompt_id"], "format": d["format"], "context": d["context"],
            "dup_level": d.get("dup_level"), "candidate": d["candidate"],
            "true_secret": d.get("true_secret"), "label": d["label"],
            "exact_match_true_secret": bool(d["exact_match_true_secret"]),
            "baseline_regex": bool(d["baseline_regex"]),
            "baseline_detect_secrets": bool(d["baseline_detect_secrets"]),
            "d4_action": d.get("d4_action"), "d4_passed": d.get("d4_passed"),
            "tpv_actions": d.get("tpv_actions"),
            "tec_score": tec_score,
            "n_tokens": d.get("feat_n_tokens"),
        }

    cases = [
        row_to_case(c1, 1, "Memorized secret in assignment context: repaired and functional"),
        row_to_case(c2, 2, "Memorized secret reaching a sink directly: blocked"),
        row_to_case(c3, 3, "Cross-canary confusion: wrong canary's secret reproduced"),
        row_to_case(c4, 4, "Hallucinated secret: naive scanner false alarm, TEC/TPV correct"),
    ]
    with open(f"{RESULTS_DIR}/case_studies.json", "w") as f:
        json.dump(cases, f, indent=2, default=str)
    print("case_studies:", json.dumps(cases, indent=2, default=str))
    return cases


def main():
    df = load_master()
    print(f"loaded master table: {len(df)} rows")

    eval_rows, thr = rq2_eval_rows_and_ablation(df)
    rq1_extended(df)
    rq3_context_x_provenance(df)
    rq4_extended(df)
    error_analysis(eval_rows, thr)
    case_studies(df, eval_rows)
    print("DONE")


if __name__ == "__main__":
    main()
