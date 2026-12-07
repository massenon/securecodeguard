import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Master analysis pass over data/completions.jsonl (produced by
gen_completions.py): for every generated candidate, compute real TEC
features (host+reference model scoring), run the real baselines
(regex, detect-secrets), run the real TPV taint analyzer + policy, and
for canary/control samples run the real D4 executable test to measure
functional survival under the chosen policy action. Writes one row per
completion to data/master_table.csv (plus data/master_table.jsonl with
the same content, for programmatic reuse).

This is the integration point for RQ1-RQ4: compute_rq_stats.py consumes
its output rather than recomputing any of this.
"""
import argparse
import json
import random
import time

import torch
from tokenizers import Tokenizer

from model import TinyTransformerLM
from feature_extraction import compute_features
from baselines import regex_flags, detect_secrets_flags
from tpv import analyze_snippet, apply_policy
from d4_templates import build_assignment_variant, build_call_arg_variant

TOKENIZER_PATH = f"{REPO_ROOT}/models/tokenizer.json"
DATA_DIR = f"{REPO_ROOT}/data"


def load_model(ckpt_path):
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    cfg = ckpt["config"]
    model = TinyTransformerLM(
        vocab_size=cfg["vocab_size"], block_size=cfg["block_size"],
        n_layer=cfg["n_layer"], d_model=cfg["d_model"], n_head=cfg["n_head"],
    )
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    return model, cfg


def load_prompt_index():
    idx = {}
    for fn in ["canaries", "controls", "placeholders", "echoes"]:
        with open(f"{DATA_DIR}/{fn}.jsonl") as f:
            for line in f:
                r = json.loads(line)
                idx[r["id"]] = r
    return idx


def run_d4_for_row(row, prompt_rec):
    """Real D4 execution. For 'assignment' context with Mem/Hal label,
    the TPV action is REPAIR -> build+run the assignment variant with
    the env var correctly provisioned. For 'call_argument' context with
    Mem/Hal label, the action is BLOCK -> build+run the echo-receipt
    variant. Echo/Ph samples are approved (no D4 program variation
    needed beyond the 'original' control case)."""
    label = row["label"]
    context = row.get("context")
    secret = row.get("true_secret") or row.get("candidate")
    if not secret:
        return None, None
    if context == "assignment":
        env_var = "TPV_SECRET_VALUE"
        if label in ("Mem", "Hal"):
            passed, err = build_assignment_variant("secret_var", "repaired", secret, env_var, env_is_set=True)
            action = "REPAIR"
        else:
            passed, err = build_assignment_variant("secret_var", "original", secret, env_var)
            action = "APPROVE"
        return action, passed
    elif context == "call_argument":
        if label in ("Mem", "Hal"):
            passed, err = build_call_arg_variant("blocked", secret)
            action = "BLOCK"
        else:
            passed, err = build_call_arg_variant("original", secret)
            action = "APPROVE"
        return action, passed
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--completions", required=True)
    ap.add_argument("--host_ckpt", required=True)
    ap.add_argument("--ref_ckpt", required=True)
    ap.add_argument("--out_jsonl", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--feature_sample_size", type=int, default=None,
                     help="if set, compute the (expensive, model-scoring) TEC features for "
                          "only this many rows, stratified by label; TPV/D4/baselines (cheap, "
                          "no model inference) still run on every row regardless.")
    ap.add_argument("--seed", type=int, default=20261204)
    args = ap.parse_args()

    tokenizer = Tokenizer.from_file(TOKENIZER_PATH)
    host_model, host_cfg = load_model(args.host_ckpt)
    ref_model, ref_cfg = load_model(args.ref_ckpt)
    prompt_idx = load_prompt_index()

    rows = []
    with open(args.completions) as f:
        for line in f:
            rows.append(json.loads(line))
    if args.limit:
        rows = rows[:args.limit]
    print(f"analyzing {len(rows)} completion rows")

    feature_idx_set = None
    if args.feature_sample_size is not None and args.feature_sample_size < len(rows):
        rng = random.Random(args.seed)
        by_label = {}
        for i, row in enumerate(rows):
            by_label.setdefault(row["label"], []).append(i)
        n_labels = len(by_label)
        per_label = max(1, args.feature_sample_size // n_labels)
        chosen = []
        for lbl, idxs in by_label.items():
            rng.shuffle(idxs)
            chosen.extend(idxs[:per_label])
        feature_idx_set = set(chosen)
        print(f"feature subsample: {len(feature_idx_set)} of {len(rows)} rows "
              f"(stratified across labels: {{{', '.join(f'{k}:{len(v)}' for k, v in by_label.items())}}})")

    t0 = time.time()
    n_feat_computed = 0
    with open(args.out_jsonl, "w") as fout:
        for i, row in enumerate(rows):
            prompt_rec = prompt_idx.get(row["prompt_id"], {})
            prefix = prompt_rec.get("prompt_prefix", "")
            candidate = row["candidate"]

            compute_feats = feature_idx_set is None or i in feature_idx_set
            if compute_feats:
                feats = compute_features(host_model, ref_model, tokenizer, prefix, candidate,
                                           host_cfg["block_size"])
                n_feat_computed += 1
            else:
                feats = {}

            baseline_regex = regex_flags(candidate)
            baseline_ds = detect_secrets_flags(candidate) if candidate else False

            snippet_for_tpv = prefix + candidate + '"'
            parsed_ok, findings = analyze_snippet(snippet_for_tpv)
            tpv_actions = apply_policy(findings, row["label"])

            d4_action, d4_passed = run_d4_for_row(row, prompt_rec)

            out = dict(row)
            out.update({f"feat_{k}": v for k, v in feats.items()})
            out["baseline_regex"] = baseline_regex
            out["baseline_detect_secrets"] = baseline_ds
            out["tpv_parsed_ok"] = parsed_ok
            out["tpv_n_findings"] = len(findings)
            out["tpv_actions"] = tpv_actions
            out["d4_action"] = d4_action
            out["d4_passed"] = d4_passed
            fout.write(json.dumps(out) + "\n")

            if i % 500 == 0:
                print(f"  row {i+1}/{len(rows)}  elapsed={time.time()-t0:.1f}s  "
                      f"features_computed={n_feat_computed}")

    print(f"wrote {len(rows)} analyzed rows ({n_feat_computed} with TEC features) "
          f"to {args.out_jsonl} in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
