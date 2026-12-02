# MemoryMesh — Conflict-Aware Long-Term AI Memory

A runnable MVP demonstrating memory ingestion, duplicate detection, contradiction handling,
temporal validity, provenance, a knowledge graph, and context-aware retrieval.

## Requirements
- Python 3.10 or newer
- Internet connection for installing Python packages (not needed after installation)
- No API key required

## Windows setup (PowerShell)

```powershell
cd MemoryMesh
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Then open the local URL printed in the terminal (usually http://localhost:8501).

## First demonstration
1. Click **Load demonstration data** in the sidebar.
2. Open **Memory explorer** and inspect Server A's historical and current records.
3. Open **Knowledge graph** to see the memory nodes.
4. Open **Ask memory** and ask: `What is the current Python version on Server A?`
5. Add `Server A is running Python 3.11` in **Add memory**. The system flags a conflict rather than overwriting the existing value.
6. Resolve the conflict in **Memory explorer** by selecting the fact you want to trust.
7. Ask `What was the previous version on Server A?`

## Supported natural-language patterns in this MVP
- `Server A uses Python 3.10`
- `Server A runs Python 3.10`
- `Server A is running Python 3.10`
- `Server A migrated to Python 3.12`
- `Server A upgraded to Python 3.12`
- `Server A moved to Python 3.12`

The structured entry form supports other entities and attributes without natural-language extraction.

## Important design notes
- Explicit migration/update language supersedes the previous current value but retains it as historical.
- A new conflicting assertion does not automatically replace the existing value.
- Manual resolution is available and the chosen value becomes current.
- Provenance and source confidence are stored with each memory.
- Confidence is a source-confidence field in this MVP; it is not a calibrated probability.
- The initial extractor is deterministic and domain-focused. This keeps the prototype reliable and API-independent under a short deadline.

## Limitations / next upgrades
- Add entity and attribute extraction for arbitrary domains.
- Add optional LLM extraction with schema validation.
- Add user authentication and multi-user isolation before production use.
- Add stronger temporal ordering and source reliability policies.
- Add unit tests and evaluation metrics for conflict detection.

## Project structure
```text
MemoryMesh/
├── app.py
├── core/
│   ├── extractor.py
│   ├── memory_store.py
│   ├── conflict_engine.py
│   ├── temporal_engine.py
│   ├── graph_engine.py
│   └── retrieval_engine.py
├── database/
│   └── db.py
├── data/
├── requirements.txt
└── sample_data.py
```
