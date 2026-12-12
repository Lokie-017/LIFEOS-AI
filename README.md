# LIFEOS AI

LIFEOS AI is a personalized life-management and AI tutoring application built with FastAPI, Streamlit, SQLAlchemy, SQLite, Pydantic, and Groq.

## Requirements

- Python virtual environment
- Groq API key

## Configuration

Create or update `.env` in the project root:

```text
GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_TIMEOUT_SECONDS=30
DATABASE_URL=sqlite:///./data/lifeos.db
API_BASE_URL=http://127.0.0.1:8000
```

Do not commit `.env` or expose API keys in logs or documentation.

## Run the Backend

```powershell
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

## Run the Frontend

```powershell
.\venv\Scripts\python.exe -m streamlit run frontend/app.py
```

## Run Tests

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

## Database

The application uses `data/lifeos.db`. Startup runs SQLAlchemy table creation but does not replace or recreate existing records.
