import unittest
from core.extractor import extract_fact
from core.semantic_engine import token_similarity, contradiction_kind, values_equivalent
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
        self.assertTrue(values_equivalent("Server A uses Python 3.12", "Server A utilizes Python 3.12"))

    def test_negation_contradiction(self):
        self.assertEqual(contradiction_kind("uses Python 3.12", "does not use Python 3.12"), "polarity_conflict")

    def test_regression_suite(self):
        report = run_evaluation()
        self.assertEqual(report["failed"], 0)

if __name__ == "__main__":
    unittest.main()
