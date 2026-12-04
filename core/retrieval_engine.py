
import re

from database.db import fetch_all_memories
from core.temporal_engine import timeline_for
from core.semantic_engine import token_similarity
from core.source_reliability import evidence_score


CONTEXTS = (
    "production",
    "testing",
    "development",
    "staging",
    "qa",
    "uat",
    "local",
    "cloud",
    "general",
)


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


def _extract_context(question):
    q = question.lower()

    for context in CONTEXTS:
        if re.search(r"\b" + re.escape(context) + r"\b", q):
            return context

    return None


def _rank_evidence(memories):
    evidence = []

    for memory in memories:
        score = evidence_score(
            memory["source"],
            memory["confidence"]
        )

        evidence.append({
            **memory,
            **score
        })

    evidence.sort(
        key=lambda item: item["evidence_score"],
        reverse=True
    )

    return evidence


def _conflict_response(memories, match_score, context=None):
    evidence = _rank_evidence(memories)

    values = ", ".join(
        f"{m['value']} (memory #{m['id']}, "
        f"evidence score: {m['evidence_score']:.2f})"
        for m in evidence
    )

    context_text = (
        f" in {context.title()}"
        if context and context != "general"
        else ""
    )

    return {
        "answer": (
            f"I cannot safely determine the current value"
            f"{context_text} because conflicting memories exist."
        ),
        "explanation": (
            f"Conflicting evidence exists{context_text}: {values}. "
            f"Matched entity with score {match_score:.2f}. "
            "Evidence is ranked using heuristic source reliability "
            "and stated confidence. The highest score does not "
            "automatically establish truth. Resolve the conflict "
            "before relying on one value."
        ),
        "evidence": evidence
    }


def _resolved_response(memory, match_score, intent, context=None):
    score = evidence_score(
        memory["source"],
        memory["confidence"]
    )

    if intent == "provenance":
        answer = (
            f"{memory['value']} — source: {memory['source']}."
        )
    else:
        answer = f"The current value is {memory['value']}."

    context_text = (
        f" in {context.title()}"
        if context and context != "general"
        else ""
    )

    return {
        "answer": answer,
        "explanation": (
            f"Retrieved from the current memory{context_text}. "
            f"Matched entity with score {match_score:.2f}. "
            f"Evidence score {score['evidence_score']:.2f} "
            f"(source category: {score['category']}; "
            "heuristic, not calibrated). "
            f"Valid from {memory['valid_from']}."
        ),
        "evidence": [{**memory, **score}]
    }


def _answer_for_context(
    scoped_memories,
    match_score,
    intent,
    context,
    requested_date=None
):
    if not scoped_memories:
        return {
            "answer": "No applicable memory was found for this context.",
            "explanation": (
                f"No memories were found in {context.title()}."
            ),
            "evidence": []
        }

    # Historical queries
    if intent == "history":
        historical = [
            m for m in scoped_memories
            if m["status"] == "historical"
        ]

        if historical:
            return {
                "answer": "Historical values: " + ", ".join(
                    f"{m['value']} (valid from {m['valid_from']})"
                    for m in historical
                ),
                "explanation": (
                    f"Retrieved from preserved historical records "
                    f"in {context.title()}."
                ),
                "evidence": historical
            }

    # Date-specific queries
    if requested_date:
        eligible = [
            m for m in scoped_memories
            if m.get("valid_from")
            and m["valid_from"] <= requested_date
            and (
                not m.get("valid_to")
                or requested_date < m["valid_to"]
            )
        ]

        if not eligible:
            return {
                "answer": "No applicable memory was found for that date.",
                "explanation": (
                    f"No memory was valid on {requested_date} "
                    f"in {context.title()}."
                ),
                "evidence": []
            }

        scoped_memories = eligible

    # Check conflicts BEFORE returning a current value.
    conflicts = [
        m for m in scoped_memories
        if m["status"] == "conflict"
    ]

    if conflicts:
        return _conflict_response(
            conflicts,
            match_score,
            context
        )

    # Find current records in this context.
    current = [
        m for m in scoped_memories
        if m["status"] == "current"
    ]

    if requested_date and current:
        latest_date = max(m["valid_from"] for m in current)
        current = [
            m for m in current
            if m["valid_from"] == latest_date
        ]

    if current:
        # Avoid selecting arbitrarily if multiple values exist.
        unique_values = {m["value"] for m in current}

        if len(unique_values) > 1:
            return _conflict_response(
                current,
                match_score,
                context
            )

        return _resolved_response(
            current[0],
            match_score,
            intent,
            context
        )

    return {
        "answer": "No applicable current memory was found.",
        "explanation": (
            f"No current memory exists in {context.title()}."
        ),
        "evidence": scoped_memories
    }


def answer_question(question):
    memories = fetch_all_memories()
    q = (question or "").strip()

    if not q:
        return {
            "answer": "Please enter a question.",
            "explanation": "The question cannot be empty.",
            "evidence": []
        }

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

    intent = _intent(q)
    context = _extract_context(q)

    date_match = re.search(
        r"\b(20\d{2}-\d{2}-\d{2})\b",
        q
    )

    requested_date = (
        date_match.group(1)
        if intent == "temporal" and date_match
        else None
    )

    # Retrieve only records belonging to the identified subject.
    subject_memories = [
        m for m in memories
        if m["subject"] == subject
    ]

    # If the user explicitly specifies a context, isolate it.
    if context:
        scoped_memories = [
            m for m in subject_memories
            if (m.get("context") or "general").lower() == context
        ]

        return _answer_for_context(
            scoped_memories,
            match_score,
            intent,
            context,
            requested_date
        )

    # If no context was specified, avoid mixing separate contexts.
    available_contexts = sorted({
        (m.get("context") or "general").lower()
        for m in subject_memories
    })

    if len(available_contexts) > 1:
        context_summaries = []
        all_evidence = []

        for ctx in available_contexts:
            scoped = [
                m for m in subject_memories
                if (m.get("context") or "general").lower() == ctx
            ]

            result = _answer_for_context(
                scoped,
                match_score,
                intent,
                ctx,
                requested_date
            )

            context_summaries.append(
                f"{ctx.title()}: {result['answer']}"
            )
            all_evidence.extend(result["evidence"])

        return {
            "answer": (
                "This entity has context-specific memory states. "
                "Please specify a context for a single answer."
            ),
            "explanation": " | ".join(context_summaries),
            "evidence": all_evidence
        }

    # Single context, including the general context.
    ctx = available_contexts[0] if available_contexts else "general"

    return _answer_for_context(
        subject_memories,
        match_score,
        intent,
        ctx,
        requested_date
    )
