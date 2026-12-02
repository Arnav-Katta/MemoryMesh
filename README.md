# MemoryMesh — Conflict-Aware Long-Term AI Memory

MemoryMesh is a runnable MVP demonstrating persistent memory ingestion, duplicate detection, contradiction handling, temporal history, provenance tracking, knowledge graph visualization, and context-aware retrieval.

## Features
- Persistent fact storage using SQLite.
- Duplicate detection and conflict identification.
- Temporal tracking of current and historical facts.
- Provenance and source-confidence tracking.
- Manual conflict resolution.
- Knowledge graph visualization.
- Retrieval of current and historical information.

## Tech Stack
- Python 3.10+
- Streamlit
- SQLite
- NetworkX
- Pandas
- Plotly

## Requirements
- Python 3.10 or newer.
- Internet connection for installing dependencies.
- No external AI API key required.

## Installation and Setup (Windows PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks virtual environment activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Open the local URL displayed in the terminal, usually `http://localhost:8501`.

## Demonstration

1. Click **Load demonstration data** in the sidebar.
2. Open **Memory explorer** to inspect current and historical records.
3. Open **Knowledge graph** to visualize memory relationships.
4. Open **Ask memory** and ask: `What is the current Python version on Server A?`
5. Add `Server A is running Python 3.11` to demonstrate conflict detection.
6. Resolve the conflict manually in Memory explorer.
7. Ask: `What was the previous version on Server A?`

## Supported Natural-Language Patterns

- `Server A uses Python 3.10`
- `Server A runs Python 3.10`
- `Server A is running Python 3.10`
- `Server A migrated to Python 3.12`
- `Server A upgraded to Python 3.12`
- `Server A moved to Python 3.12`

Other facts can be entered using the structured entry form.

## Design Notes and Limitations

- Explicit migration or update statements supersede the previous current value while preserving historical records.
- Conflicting assertions do not silently overwrite existing facts.
- Conflicts can be resolved manually.
- Confidence represents source-confidence metadata, not a calibrated probability.
- The current extractor is deterministic and supports a limited set of software/runtime statements.
- This is an MVP prototype, not a production-ready multi-user service.

## Project Structure

```text
MemoryMesh/
├── app.py
├── core/
├── database/
├── data/
├── assets/
├── requirements.txt
├── README.md
├── sample_data.py
└── .gitignore
```

## Future Improvements

- Broader entity and attribute extraction.
- Optional LLM-based extraction with schema validation.
- User authentication and multi-user isolation.
- Stronger temporal ordering and source reliability policies.
- Unit tests and evaluation metrics.
