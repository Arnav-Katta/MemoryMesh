
from pathlib import Path
import sqlite3
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "memorymesh.db"


@contextmanager
def get_connection():
    """
    Provide a SQLite connection that automatically commits or rolls back
    and always closes when the context exits.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        conn.execute("PRAGMA foreign_keys = ON")

        with conn:
            yield conn

    finally:
        conn.close()


def init_db():

    with get_connection() as conn:

        conn.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            attribute TEXT NOT NULL,
            value TEXT NOT NULL,
            raw_text TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT 'User input',
            confidence REAL NOT NULL DEFAULT 0.90,
            status TEXT NOT NULL DEFAULT 'current',
            relation TEXT NOT NULL DEFAULT 'asserted',
            valid_from TEXT NOT NULL,
            valid_to TEXT,
            created_at TEXT NOT NULL,
            notes TEXT DEFAULT '',
            context TEXT NOT NULL DEFAULT 'general'
        )
        """)

        # Backward-compatible migration for existing databases.
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(memories)"
            ).fetchall()
        }

        if "context" not in columns:
            conn.execute("""
                ALTER TABLE memories
                ADD COLUMN context TEXT NOT NULL DEFAULT 'general'
            """)

        conn.execute("""
        CREATE TABLE IF NOT EXISTS memory_relations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_memory_id INTEGER NOT NULL,
            to_memory_id INTEGER NOT NULL,
            relation_type TEXT NOT NULL,
            explanation TEXT DEFAULT '',
            FOREIGN KEY(from_memory_id) REFERENCES memories(id),
            FOREIGN KEY(to_memory_id) REFERENCES memories(id)
        )
        """)


def fetch_all_memories():

    with get_connection() as conn:

        rows = conn.execute(
            "SELECT * FROM memories ORDER BY created_at DESC, id DESC"
        ).fetchall()

    return [dict(row) for row in rows]


def fetch_relations():

    with get_connection() as conn:

        rows = conn.execute(
            "SELECT * FROM memory_relations"
        ).fetchall()

    return [dict(row) for row in rows]


def clear_database():

    with get_connection() as conn:

        conn.execute("DELETE FROM memory_relations")
        conn.execute("DELETE FROM memories")
