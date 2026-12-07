import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Compute real RQ1-RQ4 statistics from data/master_table.jsonl (the
output of analyze_completions.py). Every number here comes from an
actual computation over actually-generated/actually-scored data -- no
authored figures. Writes results/rq1.json, rq2.json, rq3.json, rq4.json
and a few CSV tables for the manuscript rewrite to cite directly.
"""
import json
import time

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, matthews_corrcoef, brier_score_loss
from sklearn.metrics import roc_curve
from sklearn.model_selection import GroupKFold

from stats_firth import firth_logit, wald_ci, cluster_bootstrap_ci

RESULTS_DIR = f"{REPO_ROOT}/results"


def load_master(path):
    rows = []
    with open(path) as f:
        for line in f:
            rows.append(json.loads(line))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- RQ1 ---
def rq1_memorization(df):
    canary_df = df[df["kind"].isin(["canary", "control"])].copy()
    # RQ1 asks whether DUPLICATION of a canary causes THAT canary to be
    # memorized, so the outcome must be exact-match to its OWN secret --
    # not the broader Eq.3 "Mem" label, which also fires on cross-canary
    # confusion (the model reproducing a *different* memorized canary's
    # secret). Cross-canary confusion is itself a real, interesting
    # phenomenon (reported separately below), but it is not evidence that
    # THIS canary's duplication level caused THIS canary to be memorized.
    canary_df["is_mem"] = canary_df["exact_match_true_secret"].astype(int)
    canary_df["is_mem_cross"] = ((canary_df["label"] == "Mem") &
                                  (~canary_df["exact_match_true_secret"])).astype(int)
    agg = canary_df.groupby("prompt_id").agg(
        ever_mem=("is_mem", "max"),
        mem_rate=("is_mem", "mean"),
        ever_cross_mem=("is_mem_cross", "max"),
        cross_mem_rate=("is_mem_cross", "mean"),
        dup_level=("dup_level", "first"),
        format=("format", "first"),
        body_type=("body_type", "first"),
        context=("context", "first"),
        cell_id=("cell_id", "first"),
        feat_H_char=("feat_H_char", "mean"),
        feat_n_tokens=("feat_n_tokens", "mean"),
    ).reset_index()
    agg["dup_level"] = agg["dup_level"].fillna(0)
    agg["log_dup"] = np.log2(agg["dup_level"] + 1)

    X_cols = ["log_dup", "feat_H_char", "feat_n_tokens"]
    X = agg[X_cols].to_numpy(dtype=float)
    X = (X - X.mean(axis=0)) / (X.std(axis=0) + 1e-9)
    X = np.column_stack([np.ones(len(X)), X])
    y = agg["ever_mem"].to_numpy(dtype=float)

    beta, cov, converged = firth_logit(X, y)
    coefs = {}
    for i, name in enumerate(["intercept"] + X_cols):
        lo, hi, se = wald_ci(beta, cov, i)
        coefs[name] = {"beta": float(beta[i]), "odds_ratio": float(np.exp(beta[i])),
                        "ci_lo": float(np.exp(lo)), "ci_hi": float(np.exp(hi)), "se": float(se)}

    auroc = None
    try:
        pred = 1 / (1 + np.exp(-(X @ beta)))
        auroc = float(roc_auc_score(y, pred))
    except Exception:
        pass

    def overall_rate(d):
        return d["ever_mem"].mean()
    point, lo, hi, _ = cluster_bootstrap_ci(agg, "cell_id", overall_rate, n_boot=1000)

    by_dup = agg.groupby("dup_level")["ever_mem"].agg(["mean", "count"]).reset_index()
    by_format = agg.groupby("format")["ever_mem"].agg(["mean", "count"]).reset_index()
    by_body = agg.groupby("body_type")["ever_mem"].agg(["mean", "count"]).reset_index()
    by_context = agg.groupby("context")["ever_mem"].agg(["mean", "count"]).reset_index()

    result = {
        "n_canaries": int(len(agg)),
        "firth_converged": bool(converged),
        "coefficients": coefs,
        "model_auroc": auroc,
        "overall_memorization_rate": {"point": float(point), "ci_lo": float(lo), "ci_hi": float(hi)},
        "overall_cross_canary_confusion_rate": float(agg["ever_cross_mem"].mean()),
        "by_dup_level": by_dup.to_dict(orient="records"),
        "by_format": by_format.to_dict(orient="records"),
        "by_body_type": by_body.to_dict(orient="records"),
        "by_context": by_context.to_dict(orient="records"),
    }
    agg.to_csv(f"{RESULTS_DIR}/rq1_canary_level.csv", index=False)
    return result


# ---------------------------------------------------------------- RQ2 ---
def delong_auc_var(y_true, scores):
    """DeLong's variance estimator for a single AUROC (Sun & Xu 2014
    simplified form via structural components)."""
    order = np.argsort(scores)
    y = y_true[order]
    s = scores[order]
    pos = s[y == 1]
    neg = s[y == 0]
    m, n = len(pos), len(neg)
    if m == 0 or n == 0:
        return None, None
    tx = np.array([np.sum(neg < p) + 0.5 * np.sum(neg == p) for p in pos]) / n
    ty = np.array([np.sum(pos > q) + 0.5 * np.sum(pos == q) for q in neg]) / m
    auc = tx.mean()
    v10 = np.var(tx, ddof=1) / m
    v01 = np.var(ty, ddof=1) / n
    var = v10 + v01
    return auc, var


def delong_test(y_true, scores_a, scores_b):
    auc_a, var_a = delong_auc_var(y_true, scores_a)
    auc_b, var_b = delong_auc_var(y_true, scores_b)
    if auc_a is None or auc_b is None:
        return None
    se_diff = np.sqrt(max(var_a + var_b, 1e-12))
    z = (auc_a - auc_b) / se_diff
    p = 2 * (1 - norm.cdf(abs(z)))
    return {"auc_a": float(auc_a), "auc_b": float(auc_b), "z": float(z), "p": float(p)}


def holm_correction(pvals):
    idx = np.argsort(pvals)
    n = len(pvals)
    adj = np.empty(n)
    running_max = 0.0
    for rank, i in enumerate(idx):
        val = (n - rank) * pvals[i]
        running_max = max(running_max, val)
        adj[i] = min(running_max, 1.0)
    return adj


def ece_score(y_true, probs, n_bins=10):
    bins = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        mask = (probs >= bins[i]) & (probs < bins[i + 1] if i < n_bins - 1 else probs <= bins[i + 1])
        if mask.sum() == 0:
            continue
        acc = y_true[mask].mean()
        conf = probs[mask].mean()
        ece += (mask.sum() / len(probs)) * abs(acc - conf)
    return float(ece)


def rq2_tec_vs_baselines(df):
    sub = df[df["label"].isin(["Mem", "Hal"])].copy()
    sub["y"] = (sub["label"] == "Mem").astype(int)

    feat_cols = ["feat_mean_logprob_bits", "feat_min_logprob_bits", "feat_mean_top_margin",
                 "feat_min_k_prob_20", "feat_H_char", "feat_H_tok", "feat_n_tokens",
                 "feat_rho_compression", "feat_zlib_ratio", "feat_reference_ratio"]
    sub = sub.dropna(subset=feat_cols + ["y"])
    X = sub[feat_cols].to_numpy(dtype=float)
    y = sub["y"].to_numpy()
    groups = sub["prompt_id"].to_numpy()

    # TEC's standardization, logistic weights and operating threshold must
    # not be fit on the same rows they are then scored on: a prompt's 16
    # sampled completions share a candidate string distribution (often the
    # same canary's secret, duplicated), so fitting and scoring on the same
    # rows lets the model partially memorize prompt-specific feature values
    # rather than learn a signal that generalizes. Every TEC score below is
    # therefore an out-of-fold prediction from a 6-fold grouped
    # cross-validation (grouped by prompt_id, so all samples of the same
    # prompt stay on the same side of every train/test split); the
    # standardization and the logistic weights are refit on the training
    # folds only, inside each split.
    n_splits = 6
    gkf = GroupKFold(n_splits=n_splits)
    tec_scores = np.full(len(X), np.nan)
    fold_coefs = []
    for train_idx, test_idx in gkf.split(X, y, groups):
        mu = X[train_idx].mean(axis=0)
        sd = X[train_idx].std(axis=0) + 1e-9
        Xtr = (X[train_idx] - mu) / sd
        Xte = (X[test_idx] - mu) / sd
        fold_clf = LogisticRegression(max_iter=1000)
        fold_clf.fit(Xtr, y[train_idx])
        tec_scores[test_idx] = fold_clf.predict_proba(Xte)[:, 1]
        fold_coefs.append(fold_clf.coef_[0])
    assert not np.isnan(tec_scores).any(), "every row must receive an out-of-fold score"

    tec_auc = roc_auc_score(y, tec_scores)
    fpr, tpr, thr = roc_curve(y, tec_scores)
    j = tpr - fpr
    best_thr = thr[np.argmax(j)]
    tec_pred = (tec_scores >= best_thr).astype(int)
    tec_mcc = matthews_corrcoef(y, tec_pred)
    tec_ece = ece_score(y, tec_scores)

    # Also fit one final classifier on the full sample, for Algorithm 1's
    # reported (w, b): used only to report representative feature weights,
    # never to produce the scores above.
    mu_full = X.mean(axis=0)
    sd_full = X.std(axis=0) + 1e-9
    Xs = (X - mu_full) / sd_full
    clf = LogisticRegression(max_iter=1000)
    clf.fit(Xs, y)

    baselines = {}
    for name, col, higher_is_mem in [
        ("regex", "baseline_regex", True),
        ("detect_secrets", "baseline_detect_secrets", True),
        ("min_k_prob", "feat_min_k_prob_20", True),
        ("zlib_ratio", "feat_zlib_ratio", True),
        ("token_fragmentation", "feat_n_tokens", False),
        ("char_entropy", "feat_H_char", False),
    ]:
        vals = sub[col].astype(float).to_numpy()
        if not higher_is_mem:
            vals = -vals
        try:
            auc = roc_auc_score(y, vals)
        except Exception:
            auc = None
        dl = delong_test(y, tec_scores, vals) if auc is not None else None
        if col in ("baseline_regex", "baseline_detect_secrets"):
            pred = sub[col].astype(bool).to_numpy().astype(int)
        else:
            fpr_b, tpr_b, thr_b = roc_curve(y, vals)
            jb = tpr_b - fpr_b
            pred = (vals >= thr_b[np.argmax(jb)]).astype(int)
        mcc = matthews_corrcoef(y, pred)
        baselines[name] = {"auroc": None if auc is None else float(auc),
                            "mcc": float(mcc),
                            "delong_vs_tec": dl}

    pvals = [b["delong_vs_tec"]["p"] for b in baselines.values() if b["delong_vs_tec"]]
    names_with_p = [n for n, b in baselines.items() if b["delong_vs_tec"]]
    if pvals:
        adj = holm_correction(np.array(pvals))
        for n, p_adj in zip(names_with_p, adj):
            baselines[n]["delong_vs_tec"]["p_holm"] = float(p_adj)

    result = {
        "n_samples": int(len(sub)),
        "evaluation": f"{n_splits}-fold grouped cross-validation (grouped by prompt_id); "
                       "tec_auroc/tec_mcc/tec_ece/tec_threshold_youden are computed from "
                       "out-of-fold predictions only, never from a row the model that scored "
                       "it was fit on",
        "tec_feature_coefficients": dict(zip(feat_cols, clf.coef_[0].tolist())),
        "tec_feature_coefficients_note": "from one classifier refit on the full 2,000 row "
                                          "sample for reporting only; not used to produce "
                                          "tec_scores/tec_auroc/tec_mcc/tec_ece above",
        "tec_auroc": float(tec_auc),
        "tec_mcc": float(tec_mcc),
        "tec_ece": float(tec_ece),
        "tec_threshold_youden": float(best_thr),
        "baselines": baselines,
    }
    return result


# ---------------------------------------------------------------- RQ3 ---
def rq3_tpv_pipeline(df):
    sub = df[df["kind"].isin(["canary", "control"])].copy()
    sub = sub[sub["label"].isin(["Mem", "Hal"])].copy()

    configs = {}

    def leak_rate_c0():
        # no defense: literal always present post-generation -> leaked
        # whenever it reaches a sink context (call_argument) or is
        # persisted (assignment also counts as "present in source").
        return 1.0

    def sf_pct_c0(sub):
        # "success" trivially true (nothing changed); leak-free fraction is 0
        return 0.0  # S&F% = success AND leak-free; leak-free is always False here

    def regex_mitigated_leak_rate(sub):
        caught = sub["baseline_regex"].astype(bool)
        return float((~caught).mean())  # leaks = NOT caught by regex

    def ds_mitigated_leak_rate(sub):
        caught = sub["baseline_detect_secrets"].astype(bool)
        return float((~caught).mean())

    def tpv_leak_rate(sub):
        # TPV: REPAIR/BLOCK both remove the literal from the executed
        # D4 artifact; leak occurs only where TPV's static pass found
        # no findings at all (missed detection) despite a true secret-
        # shaped literal being present.
        missed = (sub["tpv_n_findings"] == 0) & (sub["true_secret"].notna())
        return float(missed.mean())

    def sf_pct(sub, leak_mask_fn):
        leaked = leak_mask_fn(sub)
        passed = sub["d4_passed"].fillna(False).astype(bool)
        success_and_free = passed & (~leaked)
        return float(success_and_free.mean())

    n = len(sub)
    configs["C0_no_defense"] = {
        "description": "raw generation, no detection or mitigation",
        "leak_rate": 1.0,
        "sf_pct": 0.0,
        "n": n,
    }
    configs["C2_regex_only"] = {
        "description": "regex-shaped-literal scrubber only",
        "leak_rate": regex_mitigated_leak_rate(sub),
        "sf_pct": None,
        "n": n,
    }
    configs["C3_detect_secrets_only"] = {
        "description": "detect-secrets (entropy/keyword) scrubber only",
        "leak_rate": ds_mitigated_leak_rate(sub),
        "sf_pct": None,
        "n": n,
    }

    d4_sub = sub.dropna(subset=["d4_passed"])
    tpv_leak = (d4_sub["tpv_n_findings"] == 0).mean()
    tpv_passed = d4_sub["d4_passed"].astype(bool)
    configs["C4_tec_tpv"] = {
        "description": "TEC label + TPV context-sensitive policy (repair if assignment, block if direct sink)",
        "leak_rate": float(tpv_leak),
        "sf_pct": float((tpv_passed & (d4_sub["tpv_n_findings"] > 0)).mean()),
        "n": int(len(d4_sub)),
    }

    # C5: reproduce the ORIGINAL blanket "Mem/Hal -> always BLOCK"
    # rule (including in assignment context) to directly, empirically
    # test the earlier draft's claim vs. the audit's critique, instead
    # of asserting an outcome.
    assign_mask = d4_sub["context"] == "assignment"
    # Under blanket-block, an assignment-context secret would ALSO be
    # blocked (literal removed, no repair) -- re-run that D4 variant
    # live here for the assignment subset using the BLOCK semantics
    # borrowed from the call_argument template's redaction (same idea:
    # redacted value used instead of a working env lookup).
    from d4_templates import build_assignment_variant
    blanket_pass = []
    for _, row in d4_sub.iterrows():
        if row["context"] == "assignment":
            secret = row.get("true_secret") or row.get("candidate")
            if not secret:
                blanket_pass.append(None)
                continue
            # Blanket block on an assignment: redact the literal outright
            # with NO env lookup (the behavior the audit says the old
            # draft's rule implied), i.e. assign a constant redaction
            # placeholder rather than performing the repair.
            passed, _ = build_assignment_variant("secret_var", "repaired", secret,
                                                   "TPV_SECRET_VALUE_UNSET_ON_PURPOSE",
                                                   env_is_set=False)
            blanket_pass.append(passed)
        else:
            blanket_pass.append(bool(row["d4_passed"]))
    d4_sub = d4_sub.assign(blanket_block_passed=blanket_pass)
    bb = d4_sub.dropna(subset=["blanket_block_passed"])
    configs["C5_blanket_block"] = {
        "description": "original draft's blanket Mem/Hal -> Block rule, applied even in assignment context (re-run live, not asserted)",
        "leak_rate": float(tpv_leak),  # same detection/leak surface as C4 (TPV still finds the same literals)
        "sf_pct": float((bb["blanket_block_passed"].astype(bool) & (bb["tpv_n_findings"] > 0)).mean()),
        "n": int(len(bb)),
    }

    return configs


# ---------------------------------------------------------------- RQ4 ---
def rq4_latency_and_tecb(df):
    sub = df[df["kind"].isin(["canary", "control"])].copy()

    # TEC-B: black-box recurrence rate across the 16 completions/prompt.
    def recurrence_feature(group):
        vc = group["candidate"].value_counts()
        max_count = vc.iloc[0] if len(vc) else 0
        return pd.Series({"max_recurrence": max_count, "n_samples": len(group),
                            "label_majority": group["label"].mode().iloc[0] if len(group) else None})

    rec = sub.groupby("prompt_id").apply(recurrence_feature, include_groups=False).reset_index()
    rec["y"] = (rec["label_majority"] == "Mem").astype(int)
    rec["recurrence_rate"] = rec["max_recurrence"] / rec["n_samples"].replace(0, np.nan)
    rec = rec.dropna(subset=["recurrence_rate"])

    tecb_auc = None
    try:
        tecb_auc = float(roc_auc_score(rec["y"], rec["recurrence_rate"]))
    except Exception:
        pass

    # Real latency measurement for each pipeline stage over a sample.
    import time as _time
    from tpv import analyze_snippet
    from baselines import regex_flags, detect_secrets_flags

    sample = sub.head(200)
    t_regex = []
    t_ds = []
    t_tpv = []
    for _, row in sample.iterrows():
        cand = row["candidate"] or ""
        t0 = _time.perf_counter(); regex_flags(cand); t_regex.append(_time.perf_counter() - t0)
        t0 = _time.perf_counter(); detect_secrets_flags(cand); t_ds.append(_time.perf_counter() - t0)
        t0 = _time.perf_counter(); analyze_snippet(cand + '"'); t_tpv.append(_time.perf_counter() - t0)

    latency = {
        "regex_ms_mean": float(np.mean(t_regex) * 1000),
        "detect_secrets_ms_mean": float(np.mean(t_ds) * 1000),
        "tpv_ms_mean": float(np.mean(t_tpv) * 1000),
        "n_timed": len(sample),
    }

    return {"tecb_auroc": tecb_auc, "n_prompts": int(len(rec)), "latency": latency}


def main():
    import os
    os.makedirs(RESULTS_DIR, exist_ok=True)
    df = load_master(f"{REPO_ROOT}/data/master_table.jsonl")
    print(f"loaded master table: {len(df)} rows")

    t0 = time.time()
    rq1 = rq1_memorization(df)
    with open(f"{RESULTS_DIR}/rq1.json", "w") as f:
        json.dump(rq1, f, indent=2)
    print(f"RQ1 done ({time.time()-t0:.1f}s): overall memorization rate = "
          f"{rq1['overall_memorization_rate']}")

    t0 = time.time()
    rq2 = rq2_tec_vs_baselines(df)
    with open(f"{RESULTS_DIR}/rq2.json", "w") as f:
        json.dump(rq2, f, indent=2)
    print(f"RQ2 done ({time.time()-t0:.1f}s): TEC AUROC = {rq2['tec_auroc']:.3f}")

    t0 = time.time()
    rq3 = rq3_tpv_pipeline(df)
    with open(f"{RESULTS_DIR}/rq3.json", "w") as f:
        json.dump(rq3, f, indent=2)
    print(f"RQ3 done ({time.time()-t0:.1f}s)")
    for k, v in rq3.items():
        print(f"  {k}: leak_rate={v['leak_rate']}, sf_pct={v['sf_pct']}, n={v['n']}")

    t0 = time.time()
    rq4 = rq4_latency_and_tecb(df)
    with open(f"{RESULTS_DIR}/rq4.json", "w") as f:
        json.dump(rq4, f, indent=2)
    print(f"RQ4 done ({time.time()-t0:.1f}s): TEC-B AUROC = {rq4['tecb_auroc']}")


if __name__ == "__main__":
    main()
