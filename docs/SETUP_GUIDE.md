# LIFEOS AI Setup Guide

## Requirements

- Windows or a supported Python environment
- Python 3.11 recommended
- Groq API key

## Setup

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `GROQ_API_KEY` locally. Do not commit `.env`.

## Run

```powershell
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload
.\venv\Scripts\python.exe -m streamlit run frontend/app.py
```

The backend uses `http://127.0.0.1:8000`. Streamlit uses `http://localhost:8501`.
