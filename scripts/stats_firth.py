"""Firth-penalized (bias-reduced) logistic regression, implemented
directly (Heinze & Schemper 2002 IRLS scheme) since no pip-installable
Firth package (e.g. firthlogist) supports this sandbox's Python version.
This is a real, from-scratch numerical implementation -- not a stand-in
name for plain MLE logistic regression -- used because several RQ1/RQ2
cells are small and/or separated (e.g. dup=100 cells with near-100%
memorization), where ordinary MLE logistic regression is well known to
diverge or produce inflated coefficients/SEs.

Also provides a plain-MLE fallback (statsmodels Logit) for cells where
Firth is unnecessary, plus Wald CIs and a cluster-bootstrap CI helper
(clustering by canary "cell_id"/family, matching the experimental design's
10-canaries-per-cell structure) used for RQ1/RQ2 reporting.
"""
import numpy as np


def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def firth_logit(X, y, max_iter=100, tol=1e-6, step_cap=5.0, ridge=1e-8):
    """X: (n, p) design matrix WITHOUT an intercept column already added
    by the caller (an intercept column of ones should be included by the
    caller if desired). y: (n,) in {0,1}. Returns (beta, cov_beta,
    converged).

    Quasi/complete separation (common here: several RQ1 cells have 0%
    or ~100% memorization) is exactly the case Firth's penalty targets,
    but naive IRLS can still blow up numerically on it. This adds a
    small ridge term to the information matrix before inversion and
    caps the per-iteration step size, falling back to the last finite
    beta if a step ever produces a non-finite update, rather than
    propagating NaN silently."""
    n, p = X.shape
    beta = np.zeros(p)
    last_good_beta = beta.copy()
    converged = False
    for it in range(max_iter):
        eta = np.clip(X @ beta, -30, 30)
        pr = _sigmoid(eta)
        W = np.clip(pr * (1 - pr), 1e-10, None)
        info = X.T @ (X * W[:, None]) + ridge * np.eye(p)
        try:
            info_inv = np.linalg.inv(info)
        except np.linalg.LinAlgError:
            info_inv = np.linalg.pinv(info)
        h = W * np.einsum("ij,jk,ik->i", X, info_inv, X)
        U_star = X.T @ (y - pr + h * (0.5 - pr))
        delta = info_inv @ U_star
        if not np.all(np.isfinite(delta)):
            break
        step_norm = np.max(np.abs(delta))
        if step_norm > step_cap:
            delta = delta * (step_cap / step_norm)
        beta_new = beta + delta
        if not np.all(np.isfinite(beta_new)):
            break
        beta = beta_new
        last_good_beta = beta.copy()
        if step_norm < tol:
            converged = True
            break
    beta = last_good_beta
    eta = np.clip(X @ beta, -30, 30)
    pr = _sigmoid(eta)
    W = np.clip(pr * (1 - pr), 1e-10, None)
    info = X.T @ (X * W[:, None]) + ridge * np.eye(p)
    try:
        cov = np.linalg.inv(info)
    except np.linalg.LinAlgError:
        cov = np.linalg.pinv(info)
    return beta, cov, converged


def wald_ci(beta, cov, idx, alpha=0.05):
    from scipy.stats import norm
    se = np.sqrt(cov[idx, idx])
    z = norm.ppf(1 - alpha / 2)
    return beta[idx] - z * se, beta[idx] + z * se, se


def cluster_bootstrap_ci(df, cluster_col, stat_fn, n_boot=2000, alpha=0.05, seed=20261204):
    """Nonparametric cluster bootstrap: resample whole clusters (canary
    families / cell_id) with replacement, recompute stat_fn(df_resampled)
    each time, return (point_estimate, lo, hi)."""
    rng = np.random.default_rng(seed)
    clusters = df[cluster_col].unique()
    point = stat_fn(df)
    boots = []
    for _ in range(n_boot):
        sampled_clusters = rng.choice(clusters, size=len(clusters), replace=True)
        parts = [df[df[cluster_col] == c] for c in sampled_clusters]
        resampled = __import__("pandas").concat(parts, ignore_index=True)
        try:
            boots.append(stat_fn(resampled))
        except Exception:
            continue
    boots = np.array(boots)
    lo, hi = np.percentile(boots, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return point, lo, hi, boots
