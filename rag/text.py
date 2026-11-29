"""Tokenisation shared by BM25 and any lexical analysis.

Security text is full of identifiers that a generic tokenizer would shred:
control IDs (AC-2, SR-13), publication numbers (800-53, 800-61r3) and version
strings. Compound tokens are therefore kept whole *and* split into parts, so a
query for "AC-2" matches the exact control while "800-53" can still match "800".
"""
import re

TOKEN = re.compile(r"[a-z0-9]+(?:[-./][a-z0-9]+)*")
SPLIT = re.compile(r"[-./]")

STOPWORDS = frozenset(
    "a an and are as at be been but by can do does for from has have how i if in "
    "into is it its of on or such than that the their then there these they this "
    "to was were what when where which who why will with would you your".split()
)


def stem(tok):
    """Deliberately minimal: fold plurals only. Aggressive stemming hurts exact-ID matching."""
    if len(tok) > 4 and tok.endswith("ies"):
        return tok[:-3] + "y"
    if len(tok) > 4 and tok.endswith("s") and not tok.endswith(("ss", "us", "is")):
        return tok[:-1]
    return tok


def tokenize(text):
    out = []
    for tok in TOKEN.findall(text.lower()):
        parts = SPLIT.split(tok)
        candidates = [tok] + parts if len(parts) > 1 else [tok]
        for c in candidates:
            if c and c not in STOPWORDS:
                out.append(stem(c))
    return out
