"""Small deterministic regression suite for MemoryMesh's offline reasoning."""
from core.semantic_engine import token_similarity, contradiction_kind, normalize_text

CASES = [
    {"name": "synonym normalization", "kind": "similarity", "a": "Server A uses Python 3.12", "b": "Server A utilizes Python 3.12", "minimum": 0.65},
    {"name": "same fact wording", "kind": "similarity", "a": "Server A runs Python 3.12", "b": "Server A running Python 3.12", "minimum": 0.65},
    {"name": "opposite polarity", "kind": "polarity", "a": "Server A uses Python 3.12", "b": "Server A does not use Python 3.12", "expected": "polarity_conflict"},
    {"name": "different versions", "kind": "different", "a": "Python 3.10", "b": "Python 3.12", "expected": "different"},
]

def run_evaluation():
    results = []
    for case in CASES:
        if case["kind"] == "similarity":
            score = token_similarity(case["a"], case["b"])
            passed = score >= case["minimum"]
            actual = score
        else:
            actual = contradiction_kind(case["a"], case["b"])
            passed = actual == case["expected"]
        results.append({**case, "actual": actual, "passed": passed})
    total = len(results)
    passed = sum(r["passed"] for r in results)
    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(passed / total, 3) if total else 0.0,
        "results": results,
        "note": "This is a small regression suite, not a statistically representative benchmark.",
    }
