
import re

from database.db import fetch_all_memories
from core.temporal_engine import current_value, timeline_for
from core.semantic_engine import token_similarity
from core.source_reliability import evidence_score


def _best_subject(question, memories):
    subjects = sorted(
        {m["subject"] for m in memories},
        key=len,
        reverse=True
    )

    exact = next(
        (s for s in subjects if s.lower() in question.lower()),
        None
    )

    if exact:
        return exact, 1.0

    ranked = [
        (token_similarity(question, s), s)
        for s in subjects
    ]
    ranked.sort(reverse=True)

    return (
        (ranked[0][1], ranked[0][0])
        if ranked and ranked[0][0] >= 0.35
        else (None, 0.0)
    )


def _intent(question):
    q = question.lower()

    if any(x in q for x in (
        "previous", "history", "historical", "before", "earlier"
    )):
        return "history"

    if any(x in q for x in (
        "when", "as of", "on date"
    )):
        return "temporal"

    if any(x in q for x in (
        "why", "source", "evidence", "who said"
    )):
        return "provenance"

    return "current"


def answer_question(question):
    memories = fetch_all_memories()
    q = (question or "").strip()

    subject, match_score = _best_subject(q, memories)

    if not subject:
        return {
            "answer": "I could not confidently identify an entity.",
            "explanation": (
                "Mention a known entity or use its exact name "
                "to avoid an incorrect retrieval."
            ),
            "evidence": []
        }

    history = timeline_for(subject)
    intent = _intent(q)

    date_match = re.search(
        r"\b(20\d{2}-\d{2}-\d{2})\b",
        q
    )

    if intent == "temporal" and date_match:
        result = current_value(
            subject,
            as_of=date_match.group(1)
        )
    else:
        result = current_value(subject)

    # Handle historical queries.
    if intent == "history":
        evidence = [
            m for m in history
            if m["status"] == "historical"
        ]

        if evidence:
            return {
                "answer": "Historical values: " + ", ".join(
                    f"{m['value']} (valid from {m['valid_from']})"
                    for m in evidence
                ),
                "explanation": (
                    "Retrieved from preserved temporal records."
                ),
                "evidence": evidence
            }

    # Handle resolved memories.
    if result["state"] == "resolved":
        m = result["memory"]

        score = evidence_score(
            m["source"],
            m["confidence"]
        )

        if intent == "provenance":
            answer = (
                f"{m['value']} — source: {m['source']}."
            )
        else:
            answer = result["answer"]

        return {
            "answer": answer,
            "explanation": (
                f"Matched entity with score {match_score:.2f}. "
                f"Evidence score {score['evidence_score']:.2f} "
                f"(source category: {score['category']}; "
                "heuristic, not calibrated). "
                f"Valid from {m['valid_from']}."
            ),
            "evidence": [
                {**m, **score}
            ]
        }

    # Handle conflicting memories and rank their evidence.
    if result["state"] == "conflict":
        evidence = [
            {
                **m,
                **evidence_score(
                    m["source"],
                    m["confidence"]
                )
            }
            for m in history
            if m["status"] == "conflict"
        ]

        # Rank evidence by score, highest first.
        evidence.sort(
            key=lambda item: item["evidence_score"],
            reverse=True
        )

        values = ", ".join(
            f"{m['value']} (memory #{m['id']}, "
            f"evidence score: {m['evidence_score']:.2f})"
            for m in evidence
        )

        return {
            "answer": (
                "I cannot safely determine the current value."
            ),
            "explanation": (
                f"Conflicting evidence exists: {values}. "
                "Evidence is ranked by heuristic source reliability "
                "and stated confidence. The highest score does not "
                "automatically establish truth. Resolve the conflict "
                "before relying on one value."
            ),
            "evidence": evidence
        }

    # Handle cases where no applicable memory is found.
    return {
        "answer": "No applicable memory was found for this entity.",
        "explanation": (
            "Add a fact for this entity or check the requested date."
        ),
        "evidence": history
    }
