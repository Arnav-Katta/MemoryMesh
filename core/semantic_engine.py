
"""Offline semantic utilities for MemoryMesh."""

import re
from difflib import SequenceMatcher

SYNONYMS = {
    "utilize": "use",
    "utilizes": "use",
    "utilized": "use",
    "uses": "use",
    "employ": "use",
    "employs": "use",
    "employed": "use",
    "runs": "run",
    "running": "run",
    "operates": "run",
    "operating": "run",
    "moved": "migrate",
    "upgraded": "migrate",
    "migrated": "migrate",
}

NEGATIONS = {
    "not", "never", "no", "without",
    "cannot", "can't", "doesn't",
    "isn't", "won't"
}


def normalize_text(text):
    words = re.findall(r"[a-z0-9_.+-]+", (text or "").lower())
    return " ".join(SYNONYMS.get(w, w) for w in words)


def token_similarity(a, b):
    aa = set(normalize_text(a).split())
    bb = set(normalize_text(b).split())

    if not aa or not bb:
        return 0.0

    jaccard = len(aa & bb) / len(aa | bb)

    sequence = SequenceMatcher(
        None,
        normalize_text(a),
        normalize_text(b)
    ).ratio()

    return round(0.6 * jaccard + 0.4 * sequence, 4)


def has_negation(text):
    words = set(re.findall(r"[a-z']+", (text or "").lower()))
    return bool(words & NEGATIONS)


def remove_negation(text):
    words = re.findall(r"[a-z0-9_.+-]+", (text or "").lower())

    ignored_words = NEGATIONS | {"do", "does", "did"}

    words = [
        SYNONYMS.get(word, word)
        for word in words
        if word not in ignored_words
    ]

    return " ".join(words)


def values_equivalent(a, b, threshold=0.88):
    return (
        normalize_text(a) == normalize_text(b)
        or token_similarity(a, b) >= threshold
    )


def facts_equivalent(value_a, raw_a, value_b, raw_b):
    """
    Two facts are duplicates only when:
    1. Their values are semantically equivalent.
    2. Their original statements have the same polarity.
    """

    if not values_equivalent(value_a, value_b):
        return False

    return has_negation(raw_a) == has_negation(raw_b)


def contradiction_kind(a, b):
    """Classify two statements as equivalent, conflicting or different."""

    na = normalize_text(a)
    nb = normalize_text(b)

    if na == nb:
        return "equivalent"

    # Opposite polarity must be checked before ordinary similarity.
    if has_negation(a) != has_negation(b):
        core_a = remove_negation(a)
        core_b = remove_negation(b)

        if token_similarity(core_a, core_b) >= 0.85:
            return "polarity_conflict"

    if token_similarity(a, b) >= 0.88:
        return "equivalent"

    return "different"
