import re
from database.db import fetch_all_memories
from core.temporal_engine import current_value, timeline_for

def answer_question(question):
    memories = fetch_all_memories()
    q = question.lower()

    # Identify the subject by matching known entity names in the question.
    subjects = sorted({m["subject"] for m in memories}, key=len, reverse=True)
    subject = next((s for s in subjects if s.lower() in q), None)

    if not subject:
        return {
            "answer": "I could not identify an entity in your question.",
            "explanation": "Mention a known subject, such as 'Server A'.",
            "evidence": []
        }

    history = timeline_for(subject)
    result = current_value(subject)

    if any(term in q for term in ("previous", "history", "historical", "before")):
        evidence = [m for m in history if m["status"] == "historical"]
        if evidence:
            values = ", ".join(f"{m['value']} (valid from {m['valid_from']})" for m in evidence)
            return {
                "answer": f"Historical value(s): {values}",
                "explanation": "These records were retained after an explicit update or manual resolution.",
                "evidence": evidence
            }

    if result["state"] == "resolved":
        m = result["memory"]
        return {
            "answer": result["answer"],
            "explanation": f"Selected because memory #{m['id']} is marked current. Source: {m['source']}; valid from {m['valid_from']}.",
            "evidence": [m]
        }

    if result["state"] == "conflict":
        evidence = [m for m in history if m["status"] == "conflict"]
        values = ", ".join(f"{m['value']} (memory #{m['id']})" for m in evidence)
        return {
            "answer": "I cannot safely determine the current value.",
            "explanation": f"Conflicting evidence exists: {values}. Resolve the conflict before treating one value as current.",
            "evidence": evidence
        }

    return {
        "answer": "No current memory was found for this subject.",
        "explanation": "Add a fact for this subject and try again.",
        "evidence": history
    }
