# LIFEOS AI

LIFEOS AI is a personalized life-management and AI tutoring application built with FastAPI, Streamlit, SQLAlchemy, SQLite, Pydantic, and Groq.

It connects personal context, memories, goals, milestones, tasks, and daily schedules in one local application.

## Core capabilities

- Profile and memory management
- Context-aware Groq chat
- Goal and milestone planning
- Task search, filtering, sorting, completion, and reopening
- Daily schedule generation and approval
- Real-data dashboard summaries
- SQLite persistence with foreign-key enforcement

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
Copy `.env.example` to `.env` and replace placeholder values locally.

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

## Documentation

- [Setup guide](docs/SETUP_GUIDE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Data flow](docs/DATA_FLOW.md)
- [API reference](docs/API_REFERENCE.md)
- [Testing guide](docs/TESTING_GUIDE.md)
- [Security notes](docs/SECURITY.md)
- [User guide](docs/USER_GUIDE.md)
- [Final product roadmap](docs/FINAL_PRODUCT_ROADMAP.md)
