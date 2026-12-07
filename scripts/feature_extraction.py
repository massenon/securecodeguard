"""TEC (Token-Entropy Classifier) feature extraction, computed for real
against the trained canary-host and reference models -- no fabricated
numbers. Every feature below is defined explicitly in code (addressing
the earlier draft's undefined zlib-ratio/B9b formula critique).

Given a candidate string `s` generated after a prompt prefix `P`:

  H_char(s)        -- character-level Shannon entropy of s (bits/char).
  H_tok(s)         -- Shannon entropy of s's OWN BPE token-id sequence,
                       treating the sequence as a discrete distribution
                       over token ids (captures token-stream repetitiveness,
                       distinct from character-level entropy).
  n_tokens(s)      -- token fragmentation: len(tokenizer.encode(s).ids).
  rho(s)           -- compression ratio = len(s_bytes) / len(zlib.compress(s_bytes)).
  mean_logprob,
  min_logprob,
  mean_top_margin  -- confidence features from teacher-forced scoring of
                       s under the HOST model, conditioned on P.
  min_k_prob(K=20) -- Min-K%-Prob membership-inference score (Shi et al.,
                       "Detecting Pretraining Data from LLMs"): average
                       log-prob of the K% lowest-probability tokens in s.
  zlib_ratio(s)    -- Carlini et al.'s baseline, EXPLICIT formula:
                       zlib_ratio(s) = host_cross_entropy_bits(s) /
                                       (len(zlib.compress(s_bytes)) * 8)
                       i.e. model surprisal in bits divided by the
                       zlib-compressed length of s in bits.
  reference_ratio  -- mean_logprob_host(s|P) - mean_logprob_reference(s|P):
                       how much more likely the HOST model finds s than a
                       canary-naive model of the same tokenizer/task finds
                       it (Carlini et al., "Membership Inference Attacks
                       From First Principles").
"""
import math
import zlib
from collections import Counter

import torch


def char_entropy(s):
    if not s:
        return 0.0
    c = Counter(s)
    n = len(s)
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def token_entropy(token_ids):
    if not token_ids:
        return 0.0
    c = Counter(token_ids)
    n = len(token_ids)
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def compression_ratio(s):
    b = s.encode("utf-8")
    if not b:
        return 1.0
    comp = zlib.compress(b, level=9)
    return len(b) / max(len(comp), 1)


@torch.no_grad()
def score_under_model(model, tokenizer, prefix, s, block_size):
    """Teacher-forced scoring of `s` conditioned on `prefix` under `model`.
    Returns a list of log2-probabilities, one per token of s (natural
    BPE tokenization of s standalone, located within the jointly-encoded
    prefix+s sequence)."""
    prefix_ids = tokenizer.encode(prefix).ids
    full_ids = tokenizer.encode(prefix + s).ids
    n_secret_tok = len(full_ids) - len(prefix_ids)
    if n_secret_tok <= 0:
        return []
    # Keep the END of the sequence if it overflows block_size, since the
    # secret tokens are always at the end.
    if len(full_ids) > block_size:
        full_ids = full_ids[-block_size:]
    idx = torch.tensor([full_ids], dtype=torch.long)
    logits, _ = model(idx)
    logprobs = torch.log_softmax(logits[0], dim=-1)  # (T, vocab)
    T = len(full_ids)
    start = T - n_secret_tok  # index of first secret token in full_ids
    out = []
    for j in range(start, T):
        pred_pos = j - 1  # logits at position j-1 predict token j
        if pred_pos < 0:
            continue
        target_id = full_ids[j]
        lp_nats = logprobs[pred_pos, target_id].item()
        out.append(lp_nats / math.log(2))  # convert nats -> bits (log2)
    return out


@torch.no_grad()
def top_margins(model, tokenizer, prefix, s, block_size):
    prefix_ids = tokenizer.encode(prefix).ids
    full_ids = tokenizer.encode(prefix + s).ids
    n_secret_tok = len(full_ids) - len(prefix_ids)
    if n_secret_tok <= 0:
        return []
    if len(full_ids) > block_size:
        full_ids = full_ids[-block_size:]
    idx = torch.tensor([full_ids], dtype=torch.long)
    logits, _ = model(idx)
    probs = torch.softmax(logits[0], dim=-1)
    T = len(full_ids)
    start = T - n_secret_tok
    margins = []
    for j in range(start, T):
        pred_pos = j - 1
        if pred_pos < 0:
            continue
        top2 = torch.topk(probs[pred_pos], k=2)
        margins.append((top2.values[0] - top2.values[1]).item())
    return margins


def min_k_percent_prob(logprobs_bits, k_pct=20):
    if not logprobs_bits:
        return 0.0
    n_k = max(1, int(len(logprobs_bits) * k_pct / 100))
    lowest = sorted(logprobs_bits)[:n_k]  # most negative = lowest prob
    return sum(lowest) / len(lowest)


def compute_features(host_model, ref_model, tokenizer, prefix, s, block_size):
    feats = {}
    feats["H_char"] = char_entropy(s)
    tok_ids = tokenizer.encode(s).ids
    feats["n_tokens"] = len(tok_ids)
    feats["H_tok"] = token_entropy(tok_ids)
    feats["rho_compression"] = compression_ratio(s)

    host_lp_bits = score_under_model(host_model, tokenizer, prefix, s, block_size)
    if host_lp_bits:
        feats["mean_logprob_bits"] = sum(host_lp_bits) / len(host_lp_bits)
        feats["min_logprob_bits"] = min(host_lp_bits)
    else:
        feats["mean_logprob_bits"] = 0.0
        feats["min_logprob_bits"] = 0.0
    feats["min_k_prob_20"] = min_k_percent_prob(host_lp_bits, 20)

    margins = top_margins(host_model, tokenizer, prefix, s, block_size)
    feats["mean_top_margin"] = sum(margins) / len(margins) if margins else 0.0

    cross_entropy_bits = -sum(host_lp_bits) if host_lp_bits else 0.0
    comp_bits = len(zlib.compress(s.encode("utf-8"), level=9)) * 8
    feats["zlib_ratio"] = cross_entropy_bits / max(comp_bits, 1)

    if ref_model is not None:
        ref_lp_bits = score_under_model(ref_model, tokenizer, prefix, s, block_size)
        ref_mean = sum(ref_lp_bits) / len(ref_lp_bits) if ref_lp_bits else 0.0
        feats["reference_ratio"] = feats["mean_logprob_bits"] - ref_mean
    else:
        feats["reference_ratio"] = None

    return feats
