<<<<<<< HEAD
# Project ECHO

Project ECHO is a Streamlit personal digital-twin knowledge assistant backed by SQLite, keyword RAG,
Google Gemini through an OpenAI-compatible client, and FastAPI.

## Prerequisites

- Python 3.11 or newer
- A Gemini API key for AI answers

## Windows setup

```powershell
cd C:\Users\subha\OneDrive\Desktop\workshop2
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY
python -m db
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.venv\Scripts\Activate.ps1
```

## Run

Streamlit:

```powershell
streamlit run app.py
```

FastAPI:

```powershell
uvicorn api:app --reload
```

Open `http://localhost:8501` for Streamlit and `http://localhost:8000/docs` for API documentation.

## Data and privacy

The application stores its SQLite database in `echo.db`. Use only fictional or public workshop data.
Uploaded documents and user text are untrusted; profile and document sources are displayed with answers.
Gemini receives approved context and can process it according to the provider's policies.

## API

- `POST /ask` with `{"question":"What programming skills are in my profile?"}`
- `GET /profile`
=======
# project-echo
>>>>>>> origin/main
