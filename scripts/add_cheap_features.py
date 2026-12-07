import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""feat_H_char, feat_n_tokens, feat_H_tok, feat_rho_compression are all
string-only computations (no model inference needed), unlike the
confidence/reference-model features. They were only populated for the
~4000-row TEC feature subsample by mistake (compute_features() bundles
them together with the expensive model-scoring features). RQ1 needs
H_char/n_tokens for EVERY canary/control row to aggregate per-prompt, so
backfill them cheaply here for all 20,160 rows without re-running any
model.
"""
import json

from tokenizers import Tokenizer
from feature_extraction import char_entropy, token_entropy, compression_ratio

TOKENIZER_PATH = f"{REPO_ROOT}/models/tokenizer.json"
IN_PATH = f"{REPO_ROOT}/data/master_table.jsonl"


def main():
    tokenizer = Tokenizer.from_file(TOKENIZER_PATH)
    tmp_path = IN_PATH + ".tmp"
    n = 0
    with open(IN_PATH) as fin, open(tmp_path, "w") as fout:
        for line in fin:
            r = json.loads(line)
            cand = r.get("candidate") or ""
            tok_ids = tokenizer.encode(cand).ids
            r["feat_H_char"] = char_entropy(cand)
            r["feat_n_tokens"] = len(tok_ids)
            r["feat_H_tok"] = token_entropy(tok_ids)
            r["feat_rho_compression"] = compression_ratio(cand)
            fout.write(json.dumps(r) + "\n")
            n += 1
    import shutil
    shutil.move(tmp_path, IN_PATH)
    print(f"backfilled cheap features for {n} rows")


if __name__ == "__main__":
    main()
