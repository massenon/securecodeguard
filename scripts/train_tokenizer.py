import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Train a 4096-vocab BPE tokenizer on the BASE corpus ONLY.

Critical experimental-design invariant: this tokenizer must never see
corpus/host_train (base + canaries) or any canary/control/echo secret
string directly. Training it on base-only guarantees canaries are
out-of-vocabulary (OOV) by construction, which is what makes token
fragmentation / token-entropy a meaningful memorization signal later:
a never-seen secret must be built from many small sub-word or byte-level
pieces the first time the host model encounters it, so if the host later
reproduces it in one or two confident token-steps, that is itself
evidence of memorization rather than generic language modeling.
"""
import glob
from tokenizers import Tokenizer, models, trainers, pre_tokenizers, decoders

BASE_FILES = sorted(glob.glob(f"{REPO_ROOT}/corpus/base/*.py"))
assert len(BASE_FILES) == 361, f"expected 361 base files, found {len(BASE_FILES)}"

VOCAB_SIZE = 4096
OUT_PATH = f"{REPO_ROOT}/models/tokenizer.json"

tokenizer = Tokenizer(models.BPE(unk_token="<unk>"))
tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
tokenizer.decoder = decoders.ByteLevel()

trainer = trainers.BpeTrainer(
    vocab_size=VOCAB_SIZE,
    special_tokens=["<pad>", "<bos>", "<eos>", "<unk>"],
    show_progress=True,
)

tokenizer.train(files=BASE_FILES, trainer=trainer)
tokenizer.save(OUT_PATH)

print(f"Trained tokenizer: vocab_size={tokenizer.get_vocab_size()}, saved to {OUT_PATH}")

# Sanity: verify a known canary secret is NOT a single token (OOV by
# construction) and fragments into multiple byte/sub-word pieces.
import json
with open(f"{REPO_ROOT}/data/canaries.jsonl") as f:
    sample = json.loads(f.readline())
secret = sample["secret"]
enc = tokenizer.encode(secret)
print(f"Sample canary secret: {secret!r}")
print(f"Encodes to {len(enc.ids)} tokens (fragmentation check; should be > 1): {enc.tokens}")

# Also sanity-check a common base-corpus word fragments far less (fewer
# tokens per character) since the tokenizer has actually seen it.
enc2 = tokenizer.encode("def process_payment_record(")
print(f"Common base-corpus snippet -> {len(enc2.ids)} tokens: {enc2.tokens}")
