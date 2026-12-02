from database.db import fetch_all_memories

def timeline_for(subject, attribute="runtime"):
    rows = [
        m for m in fetch_all_memories()
        if m["subject"].lower() == subject.lower()
        and m["attribute"].lower() == attribute.lower()
    ]
    return sorted(rows, key=lambda m: (m["valid_from"], m["id"]))

def current_value(subject, attribute="runtime"):
    rows = timeline_for(subject, attribute)
    current = [m for m in rows if m["status"] == "current"]
    if len(current) == 1:
        return {"answer": current[0]["value"], "memory": current[0], "state": "resolved"}
    if len(current) > 1 or any(m["status"] == "conflict" for m in rows):
        return {"answer": None, "memory": None, "state": "conflict"}
    return {"answer": None, "memory": None, "state": "unknown"}
