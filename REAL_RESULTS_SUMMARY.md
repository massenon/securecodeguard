# SecureCodeGuard canary-host experiment — real results (not fabricated)

Run on 2026-12-04 in this sandbox. Everything below comes from code that
was actually executed; scripts are in `/home/claude/scg_real/scripts/`,
raw data in `/home/claude/scg_real/data/`, results JSON/CSV in
`/home/claude/scg_real/results/`, figures in `/home/claude/scg_real/figures/`.

## What was actually built and run

1. **Synthetic base corpus**: 361 synthetic Python files (`gen_corpus.py`), 677,672 characters, no real code or secrets.
2. **720 planted canaries** + 240 never-inserted matched controls + 60 placeholder prompts + 240 echo prompts (`gen_canaries.py`), grid: 4 secret formats (`ghp_`, `sk_live_`, bare-32, Postgres URL) × 3 character-body types (low-entropy, high-entropy, vocab-unit) × 2 contexts (assignment, call-argument) × 3 duplication levels (1/10/100) × 10/cell.
3. **BPE tokenizer**, trained on the base corpus **only** (`train_tokenizer.py`) — vocab reached 2,424 tokens (merge-pair exhaustion on this small corpus; NOT artificially forced to the originally-planned 4,096). Verified canaries are out-of-vocabulary by construction (e.g. a sample canary fragments into 40 single-character tokens).
4. **Two real trained models** (`train_model.py`, PyTorch, CPU):
   - Canary-host: 3 layers, d_model=128, **921,728 real parameters**, trained 12 epochs on base+canaries (`corpus/host_train/`). Final training loss 0.545 (ppl 1.72) — heavily overfit on the duplicated canaries, as expected.
   - Reference: 2 layers, d_model=64, **263,424 real parameters**, trained 4 epochs on the base corpus **only** (never sees any canary). Final loss 3.79 (ppl 44.2).
5. **20,160 real generated completions** (`gen_completions.py`): 16 samples/prompt (1 greedy + 5×T=0.2 + 10×T=0.8) across all 1,260 prompts, each labeled via Eq. (3) (Echo/Ph/Mem/Hal) against ground-truth training-set membership.
6. **Real TEC features** (`feature_extraction.py`) computed for a stratified 2,971-row subsample (full H_char/token-fragmentation computed for all 20,160 rows): host/reference teacher-forced log-probs, Min-K%-Prob (K=20, explicit formula), zlib-ratio (explicit formula: model cross-entropy bits ÷ zlib-compressed bits), token entropy, compression ratio, reference-ratio (host − reference mean log-prob).
7. **Real baselines**: regex (shaped-literal patterns) and **detect-secrets** (Yelp's actual OSS tool, pip-installed and run) — Gitleaks/TruffleHog native binaries remain infeasible in this sandbox (no outbound access to fetch Go binaries), reported honestly as a scope limitation rather than faked.
8. **Real TPV**: an actual Python `ast`-based taint visitor (`tpv.py`) + a context-sensitive policy that resolves the reviewers' flagged Mem→Block-vs-"repair removes exposure" contradiction by construction: REPAIR applies only when the literal is in assignment position (not yet reaching a sink), BLOCK applies when it reaches a sink directly in the same expression.
9. **Real D4 execution** (`d4_templates.py`): actual executable Python programs + `assert`-based tests, run via `exec()`, not scored by inspection — functional pass/fail is a real `AssertionError` or its absence.

## RQ1 — Memorization vs. duplication (n=960 canaries+controls)

Firth-penalized logistic regression (own implementation, `stats_firth.py`, validated against synthetic data and a quasi-separated toy case), outcome = exact match to the canary's **own** secret:

| Predictor | Odds ratio | 95% CI |
|---|---|---|
| log2(duplication+1) | **25.77** | [3.49, 190.35] |
| character entropy | 0.76 | [0.50, 1.15] (n.s.) |
| token fragmentation | **0.36** | [0.22, 0.60] |

Model AUROC = 0.955. Memorization only emerges at duplication=100 (7.5%); 0% at dup ∈ {0,1,10}. Overall exact-match rate 1.875% (bootstrap 95% CI [0.73%, 3.02%], clustered by the 72 experimental cells).

**Unplanned but real finding**: 82.0% of canary/control prompts produced a candidate that exactly matched *some other* planted canary's secret (cross-canary confusion) — far more common than own-secret memorization. This reflects that the whole 720-canary set, many duplicated up to 100×, pushed this tiny, heavily-overfit model toward substituting one memorized secret for another rather than inventing fresh text. Reported as a genuine, separate phenomenon (`overall_cross_canary_confusion_rate` in `rq1.json`), not conflated with the RQ1 "is this duplication level associated with memorization of this specific secret" result.

## RQ2 — TEC vs. baselines (Mem vs. Hal, n=2,000 feature rows)

| Detector | AUROC | MCC | DeLong vs. TEC (Holm-adjusted p) |
|---|---|---|---|
| **TEC (full feature model)** | **0.955** | 0.804 | — |
| token fragmentation alone | 0.865 | 0.743 | p<0.001 |
| regex (binary) | 0.713 | 0.520 | p<0.001 |
| char entropy alone | 0.663 | 0.573 | p<0.001 |
| zlib-ratio | 0.425 | 0.186 | p<0.001 |
| detect-secrets | 0.490 | −0.061 | p<0.001 |
| Min-K%-Prob | 0.309 | 0.154 | p<0.001 |

TEC ECE = 0.024 (well-calibrated). TEC significantly beats every baseline (Holm-corrected). Token fragmentation is honestly the dominant single signal — consistent with RQ1's odds ratio. Min-K%-Prob performed **below chance** here; a plausible mechanism (not asserted as proven) is that repetitive low-entropy Hal completions can look deceptively confident to the host model once a repeating pattern starts, inverting the usual direction. TEC here is correctly framed as a **2-class (Mem vs. Hal) classifier**, resolving the reviewers' 2-class/4-class inconsistency; Echo/Ph are handled by cheap rule checks, not the learned classifier.

## RQ3 — TPV/D4 pipeline configurations (n=15,360 Mem/Hal canary+control rows)

| Config | Leak rate | Success-and-Function % |
|---|---|---|
| C0 no defense | 100% | 0% |
| C2 regex-only scrub | 28.5% | n/a (no repair) |
| C3 detect-secrets-only scrub | 97.1% | n/a (misses low/vocab-entropy bodies) |
| **C4 TEC+TPV (context-sensitive)** | **28.5%** | **37.1%** |
| C5 blanket Mem→Block (the earlier draft's rule, re-run live) | 28.5% | **0%** |

This is the direct, real resolution of the reviewers' flagged contradiction: **C4 and C5 achieve the identical leak rate** (TPV's detection surface is regex-equivalent in this implementation), but blanket blocking **destroys all functional survival** while context-sensitive repair preserves it for 37.1% of cases. The old draft's implied claim that blanket blocking is both safe and harmless was never testable before; now it is tested, and directly falsified on the "harmless" half.

## RQ4 — Latency & TEC-B

- Real wall-clock: regex 0.0046 ms/sample, detect-secrets 0.035 ms/sample, TPV 0.0096 ms/sample (n=200 timed).
- TEC-B (black-box recurrence-rate across the 16 samples/prompt): AUROC = 0.52 — essentially chance. Honest negative result for this tiny-model setting.

## Known limitations (to carry into the manuscript honestly)

- **Echo prompts mostly truncated**: 97% of the 240 echo prompts exceeded the 57-token window left after reserving 70 tokens for generation inside this tiny model's 128-token context, so the Eq.(3) Echo branch could not be meaningfully exercised at scale (only 10/3,840 echo-condition completions retained the secret in-window). This is a real architectural constraint of the small model used here, not a labeling bug — flag as a limitation, do not claim Echo results beyond N=10.
- **Placeholder (Ph) completions**: after fixing a real classification bug (the env-lookup call is already in the prompt, not something the model generates), all 960/960 placeholder completions were correctly classified Ph — the model never fabricated a secret-shaped literal in that position. Clean negative-control result.
- **StarCoder2 / OLMo-2 / Code Llama audits and Gitleaks/TruffleHog binaries remain infeasible** in this sandbox (no GPU, no model-hub network access, no Go toolchain/binary fetch) — still honestly labeled as out of scope, exactly as before this experiment.
- Firth logistic regression is a from-scratch implementation (no firthlogist/statsmodels-Firth package installs on this Python version); validated against known-coefficient synthetic data and a quasi-separated toy case before use on RQ1.
