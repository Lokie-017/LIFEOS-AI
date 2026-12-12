# LIFEOS AI Architecture

## Runtime

LIFEOS AI is a modular monolith:

- Streamlit frontend
- FastAPI HTTP API
- SQLAlchemy and SQLite persistence
- Groq for AI-generated chat, memories, goals, and schedules

The application should preserve this stack unless an evidence-based requirement demonstrates otherwise.

## Backend

`backend/main.py` owns application setup and registers the central API router. HTTP routes are separated under `backend/api/routes/`:

- `health.py`: health status
- `profile.py`: profile management
- `chat.py`: chat and conversation endpoints
- `memories.py`: memory CRUD
- `goals.py`: goals and milestones
- `tasks.py`: task CRUD
- `daily_plans.py`: plan, activity, generation, and approval workflows

Feature modules also provide:

- `llm_service.py`: AI Life Tutor
- `memory/`: extraction, storage, and retrieval
- `goal_intelligence/`: goal roadmaps
- `daily_planner/`: schedule generation and validation
- `models.py`: SQLAlchemy entities
- `schemas.py`: Pydantic models
- `database.py`: engine, sessions, table creation
- `config.py`: environment configuration

## AI Data Flow

Groq calls are isolated in dedicated AI modules:

- `LIFEOSAI` for tutor responses
- `MemoryExtractor` for user-fact extraction
- `GoalAnalyzer` for milestone suggestions
- `DailyScheduler` for schedule suggestions

AI outputs are validated before use. Suggestions are not saved until explicit approval. Groq failures are handled as service failures, while memory extraction or retrieval failures do not prevent a successful chat response. AI logs never record API keys or private memory content.

The target direction is separate route and service modules while preserving existing endpoint paths.

Small application services now cover chat context assembly, daily-plan validation, goal status and serialization, and task relationship/status validation.

## Frontend

Streamlit pages use `frontend/utils/api.py` for HTTP requests. The frontend contains no database access. The app dashboard reads real goals, tasks, and plans through the API.

The Profile page includes Profile and Personal Memory tabs so that personal context is managed in one product area. Existing Memory Dashboard and other feature pages remain available for compatibility.

## Persistence

SQLite is the sole application database and remains at `data/lifeos.db`. SQLAlchemy foreign-key enforcement is enabled for SQLite connections. Existing records are not replaced or recreated.
