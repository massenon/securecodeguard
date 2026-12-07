# SecureCodeGuard replication package

This repository is the replication package for the paper:

> **Memorized or Hallucinated? Token Entropy Classification and Taint Policy
> Verification of Secrets in LLM Generated Code**

It contains the corpus and canary generators, the tokenizer training script,
the model and training code, the generation script, the feature extraction
and TPV (Taint Policy Verification) modules, the statistics code, and the
figure scripts, together with the raw completions and result files, so that
every table, figure, and quoted number in the paper's results sections can be
recomputed rather than taken on trust.

## What this study does

A small, fully controlled language model ("host") is trained on a synthetic
corpus of Python files into which secret-shaped literals ("canaries") have
been planted at varying duplication levels. A second model ("reference") is
trained on the same corpus with the canaries withheld. The host model is then
sampled to see which canary secrets it reproduces, and a lightweight
classifier (TEC, Token Entropy Classification) plus a static taint-policy
verifier (TPV) are evaluated on how well they can flag or defuse the leaked
secrets without destroying the surrounding code's functionality.

No credential in this repository was ever tested against a live service.
Every planted secret and control is a synthetic string generated for this
study and matches no real service, key, or account (see `scripts/gen_canaries.py`
and `scripts/secret_patterns.py`).

### A note on withheld raw files

Because the canaries are deliberately shaped to match the token formats of
real credential types (`ghp_...`, `sk_live_...`, `postgres://user:pass@host`),
GitHub's push protection blocks any `git push` that contains them, exactly as
it would for a real, accidentally committed key. This is a false positive in
the sense that none of these strings are live credentials, but the repository
does not attempt to bypass the hundreds of individual pattern matches this
triggers. The following files are therefore **not** in this git history:

- `corpus/host_train/` (the training corpus with planted canaries)
- `data/canaries.jsonl`, `data/controls.jsonl`, `data/echoes.jsonl`
- `data/completions.jsonl`, `data/master_table.jsonl`
- `data/smoketest_completions.jsonl`, `data/smoketest_master.jsonl`
- `results/case_studies.json`, `results/rq2_eval_rows.csv`

Everything needed to recompute the paper's reported statistics without these
files is still here: `results/rq1.json`, `results/rq1_extended.json`,
`results/rq2.json`, `results/table15_metrics.json`, `results/ablation.json`,
`results/rq3.json`, `results/rq3_context_x_provenance.json`, `results/rq4.json`,
`results/rq4_extended.json`, and `results/error_analysis*.json` are all
derived, aggregate outputs that contain no credential-shaped literals and are
included in full. The withheld files are needed only to regenerate those
aggregates from scratch or to inspect individual raw completions; they are
available on request from the authors, or as a release asset attached to this
repository (GitHub release uploads are not subject to push-protection
scanning), pending a maintainer decision on where to host them permanently.

## Repository layout

| Path | Contents |
|---|---|
| `corpus/base/` | 361 synthetic Python source files shared by both models (`gen_corpus.py` output) |
| `corpus/host_train/` | the same base corpus plus the planted canaries, used only to train the host model (**withheld from git**, see below) |
| `scripts/` | all generation, training, feature-extraction, statistics, and defense code (see below) |
| `models/` | trained checkpoints (`host_epoch4.pt`, `host_epoch12.pt`, `reference_epoch4.pt`), the shared BPE tokenizer (`tokenizer.json`), and training logs |
| `data/` | raw generated completions (`completions.jsonl`), the fully featurized/labeled table (`master_table.jsonl`), and the canary/control/echo/placeholder prompt sets (**most of this directory is withheld from git**, see below) |
| `results/` | one JSON/CSV file per research question and per manuscript table, computed from `data/` |
| `diagrams/` | the matplotlib scripts that render every manuscript figure from `results/` |
| `figures/` | pre-rendered PNG output of the scripts in `diagrams/` |
| `REAL_RESULTS_SUMMARY.md` | the run log and headline numbers from the exact pipeline execution these files were produced by |

## Reproducing the pipeline end to end

All scripts resolve their own paths relative to the repository root (via
`REPO_ROOT` in each script), so they can be run from anywhere once the
repository is cloned. Install dependencies first:

```bash
pip install -r requirements.txt
```

Then, in order:

```bash
python3 scripts/gen_corpus.py          # writes corpus/base/
python3 scripts/gen_canaries.py        # writes corpus/host_train/ and data/{canaries,controls,echoes,placeholders}.jsonl
python3 scripts/train_tokenizer.py     # writes models/tokenizer.json
python3 scripts/train_model.py         # writes models/host_epoch*.pt and models/reference_epoch4.pt
python3 scripts/gen_completions.py     # writes data/completions.jsonl
python3 scripts/analyze_completions.py # labels completions, writes most of data/master_table.jsonl
python3 scripts/add_cheap_features.py  # backfills the string-only features onto the rest of master_table.jsonl
python3 scripts/compute_rq_stats.py        # RQ1-RQ4 headline statistics -> results/rq*.json
python3 scripts/compute_extended_stats.py  # extended breakdowns -> results/*_extended.json, error_analysis.json
python3 scripts/compute_table15_metrics.py # TEC-vs-baselines table -> results/table15_metrics.json
python3 scripts/make_figures.py            # figures/fig1-4
python3 diagrams/fig5_rq1.py               # figures 5-10 (one script per figure)
python3 diagrams/fig6_rq2.py
python3 diagrams/fig7_rq3.py
python3 diagrams/fig8_rq4.py
python3 diagrams/fig9_error_analysis.py
python3 diagrams/fig10_case_studies.py
```

Re-running the full pipeline involves CPU-only model training and is
reproducible but not instantaneous (the host model training step alone took
about 33 minutes in the original run; see `models/host_train.log`).

The steps from `gen_canaries.py` through `add_cheap_features.py` need the
withheld raw files described above (`corpus/host_train/`, `data/*.jsonl`) and
will not run against a plain clone of this repository until those files are
obtained separately. The steps from `compute_rq_stats.py` onward only need
`results/*.json` and `results/*.csv` (excluding `rq2_eval_rows.csv`), which
are the exact, already-committed outputs the paper's tables and figures were
built from, so those statistics and figures can be checked without
retraining or regenerating anything.

## Mapping to the paper

- **RQ1 (memorization vs. duplication)** — `results/rq1.json`, `results/rq1_extended.json`, `results/rq1_canary_level.csv`
- **RQ2 (TEC vs. baselines)** — `results/rq2.json`, `results/rq2_eval_rows.csv`, `results/table15_metrics.json`, `results/ablation.json`
- **RQ3 (TPV/D4 pipeline configurations)** — `results/rq3.json`, `results/rq3_context_x_provenance.json`
- **RQ4 (latency and TEC-B)** — `results/rq4.json`, `results/rq4_extended.json`
- **Error analysis / case studies** — `results/error_analysis.json`, `results/error_analysis_score_dist.json`, `results/case_studies.json`

## Known scope limitations

These are stated in the paper and carried over here rather than hidden:

- Only `regex` and `detect-secrets` are evaluated as external baseline
  scanners; Gitleaks and TruffleHog's native binaries could not be fetched in
  the environment this study was built in.
- Echo-prompt completions were largely truncated by the small model's context
  window (see `REAL_RESULTS_SUMMARY.md` for the exact figures), so Echo
  results are reported at low N and flagged as such.
- The host and reference models are intentionally small (921K and 263K
  parameters) to keep the whole pipeline fast, inspectable, and fully
  CPU-reproducible; the paper does not claim these results transfer to
  production-scale code models without further study.
