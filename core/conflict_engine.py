from database.db import fetch_all_memories

def get_conflicts():
    return [m for m in fetch_all_memories() if m["status"] == "conflict"]

def summarize_memory_state():
    memories = fetch_all_memories()
    return {
        "total": len(memories),
        "current": sum(m["status"] == "current" for m in memories),
        "historical": sum(m["status"] == "historical" for m in memories),
        "conflicts": sum(m["status"] == "conflict" for m in memories),
        "duplicates": sum(m["status"] == "duplicate" for m in memories),
    }
