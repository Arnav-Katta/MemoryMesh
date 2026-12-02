from datetime import date
from database.db import fetch_all_memories

def timeline_for(subject, attribute=None):
    rows = [m for m in fetch_all_memories()
            if m["subject"].lower() == subject.lower()
            and (attribute is None or m["attribute"].lower() == attribute.lower())]
    return sorted(rows, key=lambda m: (m["valid_from"], m["id"]))

def valid_at(memory, as_of):
    day = str(as_of)
    start = memory.get("valid_from") or "0001-01-01"
    end = memory.get("valid_to")
    return start <= day and (end is None or day < end)

def current_value(subject, attribute=None, as_of=None):
    rows = timeline_for(subject, attribute)
    if as_of is not None:
        candidates = [m for m in rows if valid_at(m, as_of) and m["status"] != "duplicate"]
        conflicts = [m for m in candidates if m["status"] == "conflict"]
        current = [m for m in candidates if m["status"] in ("current", "historical")]
        if conflicts or len(current) > 1:
            return {"answer": None, "memory": None, "state": "conflict", "candidates": candidates}
        if len(current) == 1:
            return {"answer": current[0]["value"], "memory": current[0], "state": "resolved", "candidates": current}
        return {"answer": None, "memory": None, "state": "unknown", "candidates": []}

    current = [m for m in rows if m["status"] == "current"]
    if len(current) == 1:
        return {"answer": current[0]["value"], "memory": current[0], "state": "resolved", "candidates": current}
    if len(current) > 1 or any(m["status"] == "conflict" for m in rows):
        return {"answer": None, "memory": None, "state": "conflict", "candidates": rows}
    return {"answer": None, "memory": None, "state": "unknown", "candidates": rows}
