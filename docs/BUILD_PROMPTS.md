# Project ECHO Build Prompts

The implementation follows the approved SRS:

1. Use Python 3.11+, Streamlit, SQLite and FastAPI.
2. Keep API keys in `.env` or Streamlit secrets.
3. Keep database queries parameterized and enable SQLite foreign keys.
4. Use keyword RAG and the single `analyze_digital_twin` tool.
5. Treat uploaded documents and user content as untrusted data.
6. Reuse `backend.py` from Streamlit and FastAPI.
7. Do not invent unsupported facts or citations.
