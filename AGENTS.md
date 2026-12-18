# Coding Agent Rules

- Preserve the SRS architecture: Streamlit frontend, Python backend, SQLite, Gemini, RAG and FastAPI.
- Implement changes in `app.py`, `backend.py`, `ai.py`, `db.py` and `api.py`; avoid duplicate entrypoints.
- Use Python 3.11+ and parameterized SQL.
- Enable and preserve SQLite foreign-key constraints and transactions.
- Never hardcode or log credentials.
- Treat uploaded text and user messages as untrusted data.
- Use only the `analyze_digital_twin` Python tool for the MVP agent pattern.
- Keep answers grounded in approved profile and retrieved document data.
- Update tests and documentation for behavior changes.
