# MemoryMesh — Conflict-Aware Long-Term AI Memory

MemoryMesh is a runnable MVP that demonstrates persistent fact storage, duplicate detection, conflict handling, temporal history, provenance tracking, a knowledge graph, and context-aware retrieval.

## Source code
The complete runnable Python project is included in **MemoryMesh_MVP.zip**. Download the archive from this repository and extract it before running the app.

## Run locally (Windows PowerShell)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

No external AI API key is required. The current MVP uses deterministic, domain-focused fact extraction with SQLite persistence and a Streamlit interface.

## Main capabilities
- Store facts with source/provenance and confidence metadata.
- Detect duplicate and conflicting assertions without silently overwriting facts.
- Preserve previous values as historical records after explicit updates.
- Resolve conflicts manually.
- Visualize memory relationships as a knowledge graph.
- Retrieve current and historical information with supporting evidence.

## Current scope and limitations
Natural-language extraction currently supports a small set of software/runtime statements; other facts can be entered through the structured form. Confidence is recorded as source-confidence metadata, not a calibrated probability. This is a prototype, not a production multi-user memory service.

## Tech stack
Python, Streamlit, SQLite, NetworkX, pandas, Plotly.