"""Transparent source reliability scoring; values are configurable heuristics."""
DEFAULT_RELIABILITY = {
    "verified_system": 1.00,
    "official_document": 0.95,
    "administrator": 0.90,
    "user_input": 0.75,
    "imported_note": 0.65,
    "unknown": 0.50,
}

def classify_source(source):
    s = (source or "").strip().lower()
    if any(x in s for x in ("audit", "verified system", "system log")):
        return "verified_system"
    if any(x in s for x in ("official", "documentation", "policy", "report")):
        return "official_document"
    if any(x in s for x in ("admin", "administrator", "operator")):
        return "administrator"
    if any(x in s for x in ("user", "manual", "form")):
        return "user_input"
    if s:
        return "imported_note"
    return "unknown"

def evidence_score(source, stated_confidence=0.5, reliability_overrides=None):
    category = classify_source(source)
    weights = dict(DEFAULT_RELIABILITY)
    if reliability_overrides:
        weights.update(reliability_overrides)
    reliability = float(weights.get(category, weights["unknown"]))
    confidence = max(0.0, min(1.0, float(stated_confidence)))
    return {
        "category": category,
        "reliability": reliability,
        "stated_confidence": confidence,
        "evidence_score": round(reliability * confidence, 4),
        "is_calibrated_probability": False,
    }
