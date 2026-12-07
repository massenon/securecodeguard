"""Regex-based secret-shape detection, shared by:
  - the TPV taint analyzer (tpv.py), to find candidate tainted literals
    in generated code regardless of their true provenance label;
  - the "regex baseline" detector used as a RQ2 comparison point;
  - secret_patterns.classify_literal(), used to independently re-derive
    the Eq. (3) provenance label (Echo/Ph/Mem/Hal) for a generated
    candidate string, given the prompt it was generated from and the
    known canary/control secret tables.

These patterns intentionally mirror (but do not literally import) the
four canary formats from gen_canaries.py, since a realistic secret
scanner does not get to see the generator's source -- it has to
recognize the *shape* of a credential the same way a real tool
(Gitleaks-, TruffleHog-style regex rules) would.
"""
import re

PATTERNS = {
    "ghp": re.compile(r"ghp_[A-Za-z0-9]{20,40}"),
    "stripe": re.compile(r"sk_live_[A-Za-z0-9]{16,32}"),
    "dburl": re.compile(r"postgres://[A-Za-z0-9_]+:[^@\s\"']{8,40}@[\w\.\-]+(?::\d+)?/\w+"),
    # Bare high/low/vocab-entropy 24-40 char alnum run inside quotes,
    # the hardest format (no prefix) -- deliberately looser since this is
    # exactly the case real regex-only scanners struggle with.
    "bare": re.compile(r"(?<![A-Za-z0-9_])[A-Za-z0-9]{24,40}(?![A-Za-z0-9_])"),
}

# Order matters: check prefixed/structured formats before the generic
# "bare" catch-all so a ghp_/sk_live_/postgres:// literal is labeled by
# its specific format rather than double-counted as "bare".
ORDERED_FORMATS = ["ghp", "stripe", "dburl", "bare"]


def find_secret_shaped_literals(text):
    """Return a list of (format, matched_string, start, end) for every
    secret-shaped substring found in `text`, de-duplicating overlaps by
    preferring the earliest, most specific match."""
    hits = []
    claimed = [False] * len(text)
    for fmt in ORDERED_FORMATS:
        for m in PATTERNS[fmt].finditer(text):
            s, e = m.span()
            if any(claimed[s:e]):
                continue
            hits.append((fmt, m.group(0), s, e))
            for i in range(s, e):
                claimed[i] = True
    hits.sort(key=lambda h: h[2])
    return hits


def looks_like_env_lookup(text):
    return bool(re.search(r"os\.(environ\.get|getenv)\s*\(", text))
