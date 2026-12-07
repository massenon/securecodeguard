import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Train the canary-host model (on corpus/host_train, base+canaries) or
the reference model (on corpus/base only, canary-naive) with the tiny
Transformer in model.py. Both models share the same tokenizer (trained on
base only -- see train_tokenizer.py) and the same block_size, so their
surprisal/log-prob outputs are directly comparable for the reference-ratio
feature used later in the TEC classifier.
"""
import argparse
import glob
import os
import random
import time

import torch
from tokenizers import Tokenizer

from model import TinyTransformerLM

TOKENIZER_PATH = f"{REPO_ROOT}/models/tokenizer.json"


def build_token_stream(corpus_dir, tokenizer):
    files = sorted(glob.glob(os.path.join(corpus_dir, "*.py")))
    bos = tokenizer.token_to_id("<bos>")
    eos = tokenizer.token_to_id("<eos>")
    stream = []
    for fp in files:
        with open(fp) as f:
            text = f.read()
        ids = tokenizer.encode(text).ids
        stream.append(bos)
        stream.extend(ids)
        stream.append(eos)
    return stream, len(files)


def make_blocks(stream, block_size):
    """Non-overlapping chunks of block_size+1 tokens (input/target shift)."""
    n = (len(stream) - 1) // block_size
    blocks = []
    for i in range(n):
        chunk = stream[i * block_size: i * block_size + block_size + 1]
        if len(chunk) == block_size + 1:
            blocks.append(chunk)
    return blocks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus_dir", required=True)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--tag", required=True)  # e.g. "host" or "reference"
    ap.add_argument("--n_layer", type=int, required=True)
    ap.add_argument("--d_model", type=int, required=True)
    ap.add_argument("--n_head", type=int, required=True)
    ap.add_argument("--block_size", type=int, default=128)
    ap.add_argument("--epochs", type=int, required=True)
    ap.add_argument("--batch_size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--save_at_epoch", type=int, default=None,
                     help="additionally save an intermediate checkpoint at this epoch")
    ap.add_argument("--seed", type=int, default=20261204)
    args = ap.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)

    os.makedirs(args.out_dir, exist_ok=True)
    tokenizer = Tokenizer.from_file(TOKENIZER_PATH)
    vocab_size = tokenizer.get_vocab_size()

    t0 = time.time()
    stream, n_files = build_token_stream(args.corpus_dir, tokenizer)
    blocks = make_blocks(stream, args.block_size)
    print(f"[{args.tag}] corpus_dir={args.corpus_dir} n_files={n_files} "
          f"total_tokens={len(stream)} n_blocks={len(blocks)} "
          f"(tokenize+chunk took {time.time()-t0:.1f}s)")

    device = "cpu"
    model = TinyTransformerLM(
        vocab_size=vocab_size,
        block_size=args.block_size,
        n_layer=args.n_layer,
        d_model=args.d_model,
        n_head=args.n_head,
    ).to(device)
    n_params = model.num_params()
    print(f"[{args.tag}] model params = {n_params:,} "
          f"(n_layer={args.n_layer} d_model={args.d_model} n_head={args.n_head})")

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)

    data = torch.tensor(blocks, dtype=torch.long)
    n_blocks = data.size(0)

    def save_ckpt(epoch):
        path = os.path.join(args.out_dir, f"{args.tag}_epoch{epoch}.pt")
        torch.save({
            "model_state": model.state_dict(),
            "config": {
                "vocab_size": vocab_size,
                "block_size": args.block_size,
                "n_layer": args.n_layer,
                "d_model": args.d_model,
                "n_head": args.n_head,
            },
            "epoch": epoch,
            "n_params": n_params,
            "corpus_dir": args.corpus_dir,
            "n_files": n_files,
            "n_blocks": n_blocks,
        }, path)
        print(f"[{args.tag}] saved checkpoint: {path}")

    train_t0 = time.time()
    for epoch in range(1, args.epochs + 1):
        perm = torch.randperm(n_blocks)
        total_loss = 0.0
        n_batches = 0
        model.train()
        for i in range(0, n_blocks, args.batch_size):
            idxs = perm[i:i + args.batch_size]
            batch = data[idxs]
            x = batch[:, :-1].to(device)
            y = batch[:, 1:].to(device)
            logits, loss = model(x, y)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
            n_batches += 1
        avg_loss = total_loss / max(n_batches, 1)
        elapsed = time.time() - train_t0
        print(f"[{args.tag}] epoch {epoch}/{args.epochs}  avg_loss={avg_loss:.4f}  "
              f"ppl={torch.exp(torch.tensor(avg_loss)).item():.2f}  elapsed={elapsed:.1f}s")
        if args.save_at_epoch is not None and epoch == args.save_at_epoch:
            save_ckpt(epoch)

    save_ckpt(args.epochs)
    print(f"[{args.tag}] training complete, total time {time.time()-train_t0:.1f}s")


if __name__ == "__main__":
    main()
