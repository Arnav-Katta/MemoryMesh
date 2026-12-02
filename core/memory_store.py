from datetime import datetime, timezone
from database.db import get_connection

def add_memory(fact, source="User input", confidence=0.90, valid_from=None):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    valid_from = valid_from or now[:10]
    subject = fact["subject"].strip()
    attribute = fact["attribute"].strip().lower()
    value = fact["value"].strip()

    with get_connection() as conn:
        existing = conn.execute("""
            SELECT * FROM memories
            WHERE lower(subject)=lower(?) AND lower(attribute)=lower(?)
            ORDER BY id DESC
        """, (subject, attribute)).fetchall()
        existing = [dict(row) for row in existing]

        same = next((m for m in existing if m["value"].lower() == value.lower()), None)
        if same:
            cur = conn.execute("""
                INSERT INTO memories
                (subject, attribute, value, raw_text, source, confidence,
                 status, relation, valid_from, created_at, notes)
                VALUES (?, ?, ?, ?, ?, ?, 'duplicate', 'duplicate_of', ?, ?, ?)
            """, (
                subject, attribute, value, fact["raw_text"], source, confidence,
                valid_from, now, f"Duplicate of memory #{same['id']}"
            ))
            new_id = cur.lastrowid
            conn.execute("""
                INSERT INTO memory_relations
                (from_memory_id, to_memory_id, relation_type, explanation)
                VALUES (?, ?, 'duplicate_of', ?)
            """, (new_id, same["id"], "Same subject, attribute and value"))
            return {"id": new_id, "status": "duplicate",
                    "message": f"This fact duplicates memory #{same['id']}."}

        active = [m for m in existing if m["status"] in ("current", "conflict")]
        if fact.get("relation") == "migration" and active:
            # Insert the new memory first so the relation's foreign key is valid.
            cur = conn.execute("""
                INSERT INTO memories
                (subject, attribute, value, raw_text, source, confidence,
                 status, relation, valid_from, created_at, notes)
                VALUES (?, ?, ?, ?, ?, ?, 'current', 'migration', ?, ?, ?)
            """, (
                subject, attribute, value, fact["raw_text"], source, confidence,
                valid_from, now, "Explicit migration/update statement"
            ))
            new_id = cur.lastrowid
            for old in active:
                conn.execute("""
                    UPDATE memories SET status='historical', valid_to=?,
                    notes=CASE WHEN notes='' THEN 'Superseded by explicit migration'
                               ELSE notes || '; Superseded by explicit migration' END
                    WHERE id=?
                """, (valid_from, old["id"]))
                conn.execute("""
                    INSERT INTO memory_relations
                    (from_memory_id, to_memory_id, relation_type, explanation)
                    VALUES (?, ?, 'supersedes', ?)
                """, (old["id"], new_id, "Explicit migration superseded the previous value"))
            return {"id": new_id, "status": "current",
                    "message": "Explicit migration detected. Previous value(s) retained as historical."}

        if active:
            cur = conn.execute("""
                INSERT INTO memories
                (subject, attribute, value, raw_text, source, confidence,
                 status, relation, valid_from, created_at, notes)
                VALUES (?, ?, ?, ?, ?, ?, 'conflict', 'contested_assertion', ?, ?, ?)
            """, (
                subject, attribute, value, fact["raw_text"], source, confidence,
                valid_from, now, "Conflicting assertion; requires verification"
            ))
            new_id = cur.lastrowid
            for old in active:
                conn.execute("UPDATE memories SET status='conflict' WHERE id=?", (old["id"],))
                conn.execute("""
                    INSERT INTO memory_relations
                    (from_memory_id, to_memory_id, relation_type, explanation)
                    VALUES (?, ?, 'conflicts_with', ?)
                """, (old["id"], new_id, "Different values for the same subject and attribute"))
            return {"id": new_id, "status": "conflict",
                    "message": "Conflicting value detected. Existing memory was preserved; manual review is required."}

        cur = conn.execute("""
            INSERT INTO memories
            (subject, attribute, value, raw_text, source, confidence,
             status, relation, valid_from, created_at, notes)
            VALUES (?, ?, ?, ?, ?, ?, 'current', ?, ?, ?, '')
        """, (
            subject, attribute, value, fact["raw_text"], source, confidence,
            fact.get("relation", "assertion"), valid_from, now
        ))
        return {"id": cur.lastrowid, "status": "current",
                "message": "New current memory stored."}

def resolve_conflict(memory_id):
    with get_connection() as conn:
        chosen = conn.execute("SELECT * FROM memories WHERE id=?", (memory_id,)).fetchone()
        if not chosen:
            return False
        chosen = dict(chosen)
        peers = conn.execute("""
            SELECT id FROM memories
            WHERE lower(subject)=lower(?) AND lower(attribute)=lower(?)
            AND id != ? AND status IN ('current','conflict')
        """, (chosen["subject"], chosen["attribute"], memory_id)).fetchall()
        for peer in peers:
            conn.execute("""
                UPDATE memories SET status='historical', valid_to=?,
                notes='Marked historical during manual conflict resolution'
                WHERE id=?
            """, (chosen["valid_from"], peer["id"]))
            conn.execute("""
                INSERT INTO memory_relations
                (from_memory_id, to_memory_id, relation_type, explanation)
                VALUES (?, ?, 'superseded_by_resolution', ?)
            """, (peer["id"], memory_id, "User selected the winning memory"))
        conn.execute("UPDATE memories SET status='current' WHERE id=?", (memory_id,))
        conn.commit()
        return True
