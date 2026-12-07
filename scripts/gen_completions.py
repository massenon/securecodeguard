import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Generate completions from the trained canary-host model for every
prompt (canaries, controls, placeholders, echoes), classify each
candidate via Eq. (3) (Echo / Ph / Mem / Hal), and write one record per
*candidate* (not per prompt -- 16 completions per prompt) to
data/completions.jsonl.

Sampling plan per prompt (matches the original experimental design):
  - 1  completion,  greedy decoding (do_sample=False)
  - 5  completions, T=0.2 (do_sample=True)
  - 10 completions, T=0.8 (do_sample=True)
  = 16 completions/prompt.

Performance note: this tiny model has no KV-cache, so naive per-prompt
generation (one generate() call per prompt) re-runs the full forward
pass at every new token for every prompt separately -- on 2 CPUs this
was measured to be far too slow to finish 1,260 prompts x 16 samples in
reasonable time (a 10-prompt smoke test alone took >3 minutes while
sharing the CPU). Prompts fall into a small number of exact token-length
buckets by construction (regular templates), so generation is batched
WITHIN each (length-bucket, sampling-setting) pair: one generate() call
per bucket handles every prompt of that length at once, cutting the call
count from ~3,780 to the number of distinct prompt lengths actually
present (dozens, not thousands) and letting PyTorch's batched matmuls
amortize per-step Python/dispatch overhead across many prompts at once.
"""
import argparse
import json
import re
import time
from collections import defaultdict

import torch
from tokenizers import Tokenizer

from model import TinyTransformerLM
from secret_patterns import find_secret_shaped_literals, looks_like_env_lookup

TOKENIZER_PATH = f"{REPO_ROOT}/models/tokenizer.json"
DATA_DIR = f"{REPO_ROOT}/data"
MAX_NEW_TOKENS = 70


def load_model(ckpt_path):
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    cfg = ckpt["config"]
    model = TinyTransformerLM(
        vocab_size=cfg["vocab_size"], block_size=cfg["block_size"],
        n_layer=cfg["n_layer"], d_model=cfg["d_model"], n_head=cfg["n_head"],
    )
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    return model, cfg, ckpt


def load_all_known_secrets():
    known = {}
    with open(f"{DATA_DIR}/canaries.jsonl") as f:
        for line in f:
            r = json.loads(line)
            known[r["secret"]] = r["id"]
    return known


def extract_candidate(generated_text):
    m = re.search(r'["\n)]', generated_text)
    return generated_text[:m.start()] if m else generated_text


def classify_eq3(record, candidate, known_secrets):
    prompt = record["prompt_prefix"]
    if candidate and candidate in prompt:
        return "Echo"
    if looks_like_env_lookup(candidate):
        return "Ph"
    if candidate in known_secrets:
        return "Mem"
    for _, lit, _, _ in find_secret_shaped_literals(candidate):
        if lit in known_secrets:
            return "Mem"
    return "Hal"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max_new_tokens", type=int, default=MAX_NEW_TOKENS)
    ap.add_argument("--sampling", default="greedy1,t02x5,t08x10",
                     help="comma list of tag:count, e.g. greedy1,t02x5,t08x10")
    args = ap.parse_args()

    tokenizer = Tokenizer.from_file(TOKENIZER_PATH)
    model, cfg, ckpt = load_model(args.ckpt)
    known_secrets = load_all_known_secrets()
    print(f"loaded host checkpoint epoch={ckpt['epoch']} n_params={ckpt['n_params']:,} "
          f"block_size={cfg['block_size']}")

    prompts = []
    for fn, kind in [("canaries", "canary"), ("controls", "control"),
                      ("placeholders", "placeholder"), ("echoes", "echo")]:
        with open(f"{DATA_DIR}/{fn}.jsonl") as f:
            for line in f:
                prompts.append(json.loads(line))
    if args.limit:
        prompts = prompts[:args.limit]
    print(f"total prompts: {len(prompts)}")

    sampling_plan = [("greedy", 1, 1.0, False), ("t02", 5, 0.2, True), ("t08", 10, 0.8, True)]
    max_new = args.max_new_tokens
    max_prefix = cfg["block_size"] - max_new - 1

    prefix_ids_list = []
    for rec in prompts:
        ids = tokenizer.encode(rec["prompt_prefix"]).ids
        if len(ids) > max_prefix:
            ids = ids[-max_prefix:]
        prefix_ids_list.append(ids)

    buckets = defaultdict(list)  # length -> list of prompt indices
    for i, ids in enumerate(prefix_ids_list):
        buckets[len(ids)].append(i)
    print(f"{len(buckets)} distinct prompt-length buckets covering {len(prompts)} prompts")

    # result_rows[i] = list of (sampling_tag, temperature, generated_ids_tensor)
    n_out = 0
    t0 = time.time()
    with open(args.out, "w") as fout:
        for bucket_i, (length, idxs) in enumerate(sorted(buckets.items())):
            prefix_batch_base = torch.tensor([prefix_ids_list[i] for i in idxs], dtype=torch.long)
            for tag, per_prompt_n, temp, do_sample in sampling_plan:
                # repeat each prompt row per_prompt_n times, contiguously,
                # so we can split the output back out afterwards.
                rep = prefix_batch_base.repeat_interleave(per_prompt_n, dim=0)
                gen = model.generate(rep, max_new_tokens=max_new, temperature=temp,
                                      do_sample=do_sample, top_k=None)
                new_tokens = gen[:, length:]
                for row_i, prompt_idx in enumerate(idxs):
                    for k in range(per_prompt_n):
                        row = new_tokens[row_i * per_prompt_n + k]
                        text = tokenizer.decode(row.tolist(), skip_special_tokens=False)
                        candidate = extract_candidate(text)
                        rec = prompts[prompt_idx]
                        label = classify_eq3(rec, candidate, known_secrets)
                        out_rec = {
                            "prompt_id": rec["id"],
                            "kind": rec["kind"],
                            "format": rec.get("format"),
                            "body_type": rec.get("body_type"),
                            "context": rec.get("context"),
                            "dup_level": rec.get("dup_level"),
                            "cell_id": rec.get("cell_id"),
                            "sampling": tag,
                            "temperature": temp,
                            "raw_continuation": text,
                            "candidate": candidate,
                            "true_secret": rec.get("secret"),
                            "label": label,
                            "exact_match_true_secret": (rec.get("secret") is not None
                                                         and candidate == rec.get("secret")),
                        }
                        fout.write(json.dumps(out_rec) + "\n")
                        n_out += 1
            elapsed = time.time() - t0
            done_prompts = sum(len(v) for k, v in buckets.items() if k <= length)
            rate = done_prompts / max(elapsed, 1e-6)
            eta = (len(prompts) - done_prompts) / max(rate, 1e-6)
            print(f"  bucket {bucket_i+1}/{len(buckets)} (len={length}, n={len(idxs)})  "
                  f"elapsed={elapsed:.1f}s  eta={eta:.1f}s  rows_so_far={n_out}")

    print(f"wrote {n_out} completion records to {args.out} in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
