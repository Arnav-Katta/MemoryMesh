
from datetime import datetime, timezone

from database.db import get_connection
from core.semantic_engine import facts_equivalent


def _result(memory_id, status, decision, message, reason,
            affected_memory_ids=None):
    return {
        "id": memory_id,
        "status": status,
        "decision": decision,
        "message": message,
        "reason": reason,
        "affected_memory_ids": affected_memory_ids or [],
    }


def _insert_memory(
    conn, subject, attribute, value, raw_text,
    source, confidence, status, relation,
    valid_from, now, notes, context
):
    cur = conn.execute("""
        INSERT INTO memories
        (subject, attribute, value, raw_text, source, confidence,
         status, relation, valid_from, created_at, notes, context)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        subject, attribute, value, raw_text, source, confidence,
        status, relation, valid_from, now, notes, context
    ))
    return cur.lastrowid


def _add_relation(conn, from_id, to_id, relation_type, explanation):
    conn.execute("""
        INSERT INTO memory_relations
        (from_memory_id, to_memory_id, relation_type, explanation)
        VALUES (?, ?, ?, ?)
    """, (from_id, to_id, relation_type, explanation))


def _archive_memory(conn, memory_id, valid_to, note):
    conn.execute("""
        UPDATE memories
        SET status='historical',
            valid_to=?,
            notes=CASE
                WHEN notes IS NULL OR notes=''
                THEN ?
                ELSE notes || '; ' || ?
            END
        WHERE id=?
    """, (valid_to, note, note, memory_id))


def add_memory(fact, source="User input", confidence=0.90, valid_from=None):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    valid_from = valid_from or now[:10]

    # Reject incomplete facts safely.
    if not isinstance(fact, dict):
        return _result(
            None, "rejected", "REJECT",
            "Invalid fact. No memory was stored.",
            "The extracted fact must be a dictionary."
        )

    required = ("subject", "attribute", "value")
    if any(not str(fact.get(key, "")).strip() for key in required):
        return _result(
            None, "rejected", "REJECT",
            "Incomplete fact. No memory was stored.",
            "Subject, attribute, and value are required."
        )

    subject = fact["subject"].strip()
    attribute = fact["attribute"].strip().lower()
    value = fact["value"].strip()
    raw_text = str(fact.get("raw_text", "")).strip()
    context = str(fact.get("context") or "general").strip().lower()
    relation = str(fact.get("relation") or "assertion").lower()

    with get_connection() as conn:

        # Only compare memories belonging to the same context.
        existing = conn.execute("""
            SELECT * FROM memories
            WHERE lower(subject)=lower(?)
              AND lower(attribute)=lower(?)
              AND lower(COALESCE(context, 'general'))=lower(?)
            ORDER BY id DESC
        """, (subject, attribute, context)).fetchall()

        existing = [dict(row) for row in existing]

        active = [
            memory for memory in existing
            if memory["status"] in ("current", "conflict")
        ]

        # Check semantic duplicates before making any changes.
        same = next(
            (
                memory for memory in existing
                if facts_equivalent(
                    memory["value"],
                    memory.get("raw_text", ""),
                    value,
                    raw_text
                )
            ),
            None
        )

        if same:
            return _result(
                same["id"],
                "duplicate",
                "REJECT",
                f"Duplicate fact rejected. Existing memory #{same['id']} retained.",
                "An equivalent value with matching statement polarity already exists."
            )

        # Explicit correction/update. The caller or a future UI action
        # must explicitly mark the fact as a modification.
        is_modification = (
            relation in ("modification", "correction", "update", "modify")
            or str(fact.get("decision", "")).upper() == "MODIFY"
        )

        if is_modification and active:
            new_id = _insert_memory(
                conn, subject, attribute, value, raw_text,
                source, confidence, "current", "modification",
                valid_from, now,
                "Explicit correction; previous version retained",
                context
            )

            affected = []
            for old in active:
                _archive_memory(
                    conn, old["id"], valid_from,
                    "Superseded by explicit modification"
                )
                _add_relation(
                    conn, old["id"], new_id, "supersedes",
                    "Explicit modification replaced the previous version"
                )
                affected.append(old["id"])

            return _result(
                new_id, "current", "MODIFY",
                "Memory modified. Previous version retained as historical evidence.",
                "The incoming fact explicitly requested a correction or modification.",
                affected
            )

        # Explicit migration replaces active memories in this context.
        if relation == "migration" and active:
            new_id = _insert_memory(
                conn, subject, attribute, value, raw_text,
                source, confidence, "current", "migration",
                valid_from, now,
                "Explicit migration; previous value retained as history",
                context
            )

            affected = []
            for old in active:
                _archive_memory(
                    conn, old["id"], valid_from,
                    "Superseded by explicit migration"
                )
                _add_relation(
                    conn, old["id"], new_id, "supersedes",
                    "Explicit migration superseded the previous value"
                )
                affected.append(old["id"])

            return _result(
                new_id, "current", "REPLACE",
                "Explicit migration detected. Previous values retained as history.",
                "A migration statement replaced the active value in the same context.",
                affected
            )

        # Different contexts are allowed to maintain separate current values.
        other_contexts = conn.execute("""
            SELECT id, context FROM memories
            WHERE lower(subject)=lower(?)
              AND lower(attribute)=lower(?)
              AND lower(COALESCE(context, 'general')) != lower(?)
              AND status IN ('current', 'conflict')
            ORDER BY id DESC
        """, (subject, attribute, context)).fetchall()

        if not active and other_contexts:
            new_id = _insert_memory(
                conn, subject, attribute, value, raw_text,
                source, confidence, "current", relation,
                valid_from, now,
                "Coexists with memory in a different context",
                context
            )

            # Link to the most recent active memory in another context.
            other = other_contexts[0]
            _add_relation(
                conn, new_id, other["id"], "coexists_with",
                f"Both memories are retained in different contexts: "
                f"{context} and {other['context'] or 'general'}"
            )

            return _result(
                new_id, "current", "COEXIST",
                "Memory stored independently because its context differs.",
                f"The existing memory belongs to another context; this fact belongs to {context}.",
                [other["id"]]
            )

        # Same-context incompatible assertions remain visible as conflicts.
        if active:
            new_id = _insert_memory(
                conn, subject, attribute, value, raw_text,
                source, confidence, "conflict",
                "contested_assertion",
                valid_from, now,
                "Different or opposite-polarity assertion in the same context",
                context
            )

            affected = []
            for old in active:
                conn.execute("""
                    UPDATE memories SET status='conflict'
                    WHERE id=?
                """, (old["id"],))

                _add_relation(
                    conn, old["id"], new_id, "conflicts_with",
                    "Different values or opposite statement polarity in the same context"
                )
                affected.append(old["id"])

            return _result(
                new_id, "conflict", "CONFLICT",
                "Potential contradiction detected. Existing evidence was preserved for review.",
                "Incompatible assertions were found for the same subject, attribute, and context.",
                affected
            )

        # First assertion for this subject, attribute, and context.
        new_id = _insert_memory(
            conn, subject, attribute, value, raw_text,
            source, confidence, "current", relation,
            valid_from, now, "", context
        )

        return _result(
            new_id, "current", "NEW",
            "New memory stored.",
            f"No active memory was found for this subject, attribute, and context ({context})."
        )


def resolve_conflict(memory_id):
    with get_connection() as conn:

        chosen = conn.execute(
            "SELECT * FROM memories WHERE id=?",
            (memory_id,)
        ).fetchone()

        if not chosen:
            return False

        chosen = dict(chosen)
        context = chosen.get("context") or "general"

        # Resolve only peers in the same context.
        peers = conn.execute("""
            SELECT id FROM memories
            WHERE lower(subject)=lower(?)
              AND lower(attribute)=lower(?)
              AND lower(COALESCE(context, 'general'))=lower(?)
              AND id != ?
              AND status IN ('current', 'conflict')
        """, (
            chosen["subject"],
            chosen["attribute"],
            context,
            memory_id
        )).fetchall()

        for peer in peers:
            _archive_memory(
                conn, peer["id"], chosen["valid_from"],
                "Marked historical during manual conflict resolution"
            )

            _add_relation(
                conn, peer["id"], memory_id,
                "superseded_by_resolution",
                "User selected the winning memory"
            )

        conn.execute("""
            UPDATE memories
            SET status='current'
            WHERE id=?
        """, (memory_id,))

        conn.commit()
        return True
