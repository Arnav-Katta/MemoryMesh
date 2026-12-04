
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import database.db as db

from core.extractor import extract_fact
from core.memory_store import add_memory, resolve_conflict
from core.semantic_engine import (
    contradiction_kind,
    values_equivalent
)
from core.evaluation import run_evaluation


class AdvancedMemoryTests(unittest.TestCase):

    def test_general_runtime_extraction(self):
        fact = extract_fact("Server A utilizes Python 3.12")
        self.assertEqual(fact["subject"], "Server A")
        self.assertEqual(fact["attribute"], "runtime")
        self.assertEqual(fact["value"], "Python 3.12")

    def test_possessive_attribute_extraction(self):
        fact = extract_fact("Server A's region is Hyderabad")
        self.assertEqual(fact["attribute"], "region")
        self.assertEqual(fact["value"], "Hyderabad")

    def test_synonym_duplicate(self):
        self.assertTrue(
            values_equivalent(
                "Server A uses Python 3.12",
                "Server A utilizes Python 3.12"
            )
        )

    def test_negation_contradiction(self):
        self.assertEqual(
            contradiction_kind(
                "uses Python 3.12",
                "does not use Python 3.12"
            ),
            "polarity_conflict"
        )

    def test_regression_suite(self):
        report = run_evaluation()
        self.assertEqual(report["failed"], 0)

    def test_alternative_synonym_duplicate(self):
        self.assertTrue(
            values_equivalent(
                "Server X uses Node.js 20",
                "Server X utilizes Node.js 20"
            )
        )

    def test_alternative_negation_conflict(self):
        self.assertEqual(
            contradiction_kind(
                "uses MongoDB",
                "does not use MongoDB"
            ),
            "polarity_conflict"
        )

    def test_migration_runtime_extraction(self):
        fact = extract_fact("Server C migrated to Python 3.12")
        self.assertEqual(fact["subject"], "Server C")
        self.assertEqual(fact["attribute"], "runtime")
        self.assertEqual(fact["value"], "Python 3.12")

    def test_production_context_extraction(self):
        fact = extract_fact(
            "Server A uses Python 3.10 in Production"
        )
        self.assertEqual(fact["context"], "production")

    def test_testing_context_extraction(self):
        fact = extract_fact(
            "Server A uses Python 3.12 in Testing"
        )
        self.assertEqual(fact["context"], "testing")

    def test_default_general_context(self):
        fact = extract_fact("Server A uses Java 21")
        self.assertEqual(fact["context"], "general")


class MemoryEvolutionTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_memorymesh.db"

        self.db_path_patch = patch.object(
            db, "DB_PATH", self.db_path
        )
        self.db_path_patch.start()

        db.init_db()

    def tearDown(self):
        # Stop the patch before cleaning up the temporary database.
        self.db_path_patch.stop()

        # Connections should already be closed by get_connection().
        self.temp_dir.cleanup()

    def add_fact(self, text, relation=None):
        fact = extract_fact(text)

        if relation:
            fact["relation"] = relation

        return add_memory(fact)

    def get_memories(self):
        with db.get_connection() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM memories ORDER BY id"
                ).fetchall()
            ]

    def test_new_memory_decision(self):
        result = self.add_fact(
            "Server A uses Python 3.10 in Production"
        )

        self.assertEqual(result["decision"], "NEW")
        self.assertEqual(result["status"], "current")

    def test_duplicate_rejected_without_insertion(self):
        self.add_fact(
            "Server A uses Python 3.10 in Production"
        )

        result = self.add_fact(
            "Server A uses Python 3.10 in Production"
        )

        self.assertEqual(result["decision"], "REJECT")
        self.assertEqual(result["status"], "duplicate")
        self.assertEqual(len(self.get_memories()), 1)

    def test_different_contexts_coexist(self):
        self.add_fact(
            "Server A uses Python 3.10 in Production"
        )

        result = self.add_fact(
            "Server A uses Python 3.12 in Testing"
        )

        self.assertEqual(result["decision"], "COEXIST")

        memories = self.get_memories()

        self.assertEqual(len(memories), 2)
        self.assertEqual(memories[0]["context"], "production")
        self.assertEqual(memories[1]["context"], "testing")

        self.assertTrue(
            all(memory["status"] == "current" for memory in memories)
        )

    def test_migration_replaces_and_preserves_history(self):
        self.add_fact(
            "Server A uses Python 3.10 in Production"
        )

        result = self.add_fact(
            "Server A migrated to Python 3.12 in Production"
        )

        self.assertEqual(result["decision"], "REPLACE")

        memories = self.get_memories()

        old_memory = memories[0]
        new_memory = memories[1]

        self.assertEqual(old_memory["status"], "historical")
        self.assertEqual(old_memory["value"], "Python 3.10")
        self.assertEqual(new_memory["status"], "current")
        self.assertEqual(new_memory["value"], "Python 3.12")

    def test_explicit_modification(self):
        self.add_fact(
            "Server A uses Python 3.10 in Production"
        )

        result = self.add_fact(
            "Server A uses Python 3.11 in Production",
            relation="modification"
        )

        self.assertEqual(result["decision"], "MODIFY")

        memories = self.get_memories()

        self.assertEqual(len(memories), 2)
        self.assertEqual(memories[0]["status"], "historical")
        self.assertEqual(memories[1]["status"], "current")

    def test_same_context_contradiction_preserved(self):
        self.add_fact(
            "Server A uses Python 3.10 in Production"
        )

        result = self.add_fact(
            "Server A does not use Python 3.10 in Production"
        )

        self.assertEqual(result["decision"], "CONFLICT")

        memories = self.get_memories()

        self.assertEqual(len(memories), 2)
        self.assertTrue(
            all(memory["status"] == "conflict" for memory in memories)
        )

    def test_manual_resolution_is_context_specific(self):
        self.add_fact(
            "Server A uses Python 3.10 in Production"
        )

        self.add_fact(
            "Server A uses Python 3.12 in Testing"
        )

        conflict_result = self.add_fact(
            "Server A uses Python 3.11 in Production"
        )

        self.assertEqual(conflict_result["decision"], "CONFLICT")

        self.assertTrue(
            resolve_conflict(conflict_result["id"])
        )

        memories = self.get_memories()

        production = [
            memory for memory in memories
            if memory["context"] == "production"
        ]

        testing = [
            memory for memory in memories
            if memory["context"] == "testing"
        ]

        self.assertEqual(
            sum(m["status"] == "current" for m in production), 1
        )

        self.assertEqual(
            sum(m["status"] == "historical" for m in production), 1
        )

        self.assertEqual(len(testing), 1)
        self.assertEqual(testing[0]["status"], "current")


if __name__ == "__main__":
    unittest.main()
