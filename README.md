# MemoryMesh — Conflict-Aware Long-Term AI Memory

MemoryMesh is an offline-first prototype for persistent memory ingestion, conflict-aware storage, temporal history, provenance-aware retrieval and knowledge-graph exploration.

## Advanced prototype capabilities
- Generalized deterministic fact extraction for runtime, state and possessive attribute statements.
- Semantic normalization using synonym mapping, token overlap and string similarity.
- Polarity/negation-aware contradiction classification.
- Semantic duplicate grouping for sufficiently similar normalized facts.
- Temporal validity intervals and date-scoped memory lookup.
- Source-category reliability heuristics combined with user-supplied confidence.
- Evidence-ranked retrieval with entity matching and query-intent detection.
- Knowledge graph links for duplicates, conflicts, supersession and detected entity mentions.
- Built-in regression evaluation dashboard and unit tests.

## Important scope and limitations
This version does not use a trained LLM or embedding model by default. Its semantic layer is a transparent, offline heuristic system, not human-level language understanding. Source reliability and evidence scores are configurable-style heuristics, not calibrated probabilities. Formal calibration requires a labeled dataset. Entity linking is based on explicit entity-name mentions; it is not full ontology reasoning. The evaluation set is a small regression suite, not a statistically representative benchmark. Do not describe these prototype functions as production-grade AI.

## Tech stack
Python 3.10+, Streamlit, SQLite, NetworkX, pandas and Plotly. No external AI API key is required.

## Run locally (Windows PowerShell)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Demonstration
1. Load demonstration data.
2. Add a statement such as `Server A utilizes Python 3.12`.
3. Add an equivalent statement using different wording to inspect duplicate handling.
4. Add a contradictory assertion such as `Server A does not use Python 3.12`.
5. Inspect the conflict and resolve it manually.
6. Use Ask memory for current and historical values.
7. Open Evaluation to run the built-in regression cases.

## Tests
```powershell
python -m unittest discover -s tests -v
```

## Project structure
```text
MemoryMesh/
├── app.py
├── core/
│   ├── extractor.py
│   ├── semantic_engine.py
│   ├── source_reliability.py
│   ├── evaluation.py
│   ├── memory_store.py
│   ├── conflict_engine.py
│   ├── temporal_engine.py
│   ├── graph_engine.py
│   └── retrieval_engine.py
├── database/
├── tests/
├── requirements.txt
└── README.md
```

## Further research-grade upgrades
- Optional local sentence-embedding model for deeper semantic similarity.
- Entity resolution and multi-hop graph inference beyond explicit name mentions.
- Human-labeled source reliability learning and confidence calibration.
- Larger benchmark datasets with precision, recall, F1, retrieval accuracy and temporal QA metrics.
- User authentication, multi-user isolation and durable managed storage before production use.
