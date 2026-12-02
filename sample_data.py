from database.db import clear_database
from core.extractor import extract_fact
from core.memory_store import add_memory

def load_demo_data():
    clear_database()
    examples = [
        ("Server A uses Python 3.10", "Deployment inventory", 0.96),
        ("Server A migrated to Python 3.12", "Change management ticket #CH-104", 0.99),
        ("Database B uses PostgreSQL 15", "Infrastructure inventory", 0.95),
        ("API Gateway uses Node.js 20", "Service catalog", 0.93),
    ]
    for text, source, confidence in examples:
        fact = extract_fact(text)
        if fact:
            add_memory(fact, source=source, confidence=confidence)
