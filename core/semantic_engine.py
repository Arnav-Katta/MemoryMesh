"""Offline semantic utilities for MemoryMesh.

This module uses normalization, synonym expansion, polarity detection and
similarity scoring. It is intentionally transparent; it is not an LLM or a
trained embedding model.
"""
import re
from difflib import SequenceMatcher

SYNONYMS = {
    "utilize": "use", "utilizes": "use", "utilized": "use",
    "employ": "use", "employs": "use", "runs": "run",
    "running": "run", "operates": "run", "operating": "run",
    "moved": "migrate", "upgraded": "migrate", "migrated": "migrate",
    "increased": "increase", "decreased": "decrease",
    "administrator": "admin", "machine": "server", "host": "server",
}
NEGATIONS = {"not", "never", "no", "without", "cannot", "can't", "doesn't", "isn't", "won't"}

def normalize_text(text):
    words = re.findall(r"[a-z0-9_.+-]+", (text or "").lower())
    return " ".join(SYNONYMS.get(w, w) for w in words)

def token_similarity(a, b):
    aa, bb = set(normalize_text(a).split()), set(normalize_text(b).split())
    if not aa or not bb:
        return 0.0
    jaccard = len(aa & bb) / len(aa | bb)
    sequence = SequenceMatcher(None, normalize_text(a), normalize_text(b)).ratio()
    return round(0.6 * jaccard + 0.4 * sequence, 4)

def has_negation(text):
    words = set(re.findall(r"[a-z']+", (text or "").lower()))
    return bool(words & NEGATIONS)

def values_equivalent(a, b, threshold=0.88):
    return normalize_text(a) == normalize_text(b) or token_similarity(a, b) >= threshold

def contradiction_kind(a, b):
    """Return equivalent, polarity_conflict, different, or uncertain."""
    na, nb = normalize_text(a), normalize_text(b)
    if na == nb:
        return "equivalent"
    if token_similarity(a, b) >= 0.88:
        return "equivalent"
    if token_similarity(a, b) >= 0.55 and has_negation(a) != has_negation(b):
        return "polarity_conflict"
    return "different"
