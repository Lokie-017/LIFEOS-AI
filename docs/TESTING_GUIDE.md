# LIFEOS AI Testing Guide

## Complete suite

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

## Test database isolation

Pytest tests that exercise SQLAlchemy models use temporary in-memory SQLite databases. Do not point test configuration at `data/lifeos.db`.

## Live provider tests

Groq-backed tests should use mocks or explicit opt-in live credentials. No test should require personal database data or silently modify existing records.
