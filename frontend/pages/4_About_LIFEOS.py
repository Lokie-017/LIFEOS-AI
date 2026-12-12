
import streamlit as st

st.title("🧠 About LIFEOS AI")

st.subheader("Your Personal AI Life Tutor")

st.divider()

st.markdown(
    """
    ## What is LIFEOS?

    LIFEOS AI is a personalized artificial intelligence
    application designed to help individuals improve
    their personal and professional development.

    ## Core Capabilities

    - Understand personal background.
    - Manage meaningful goals.
    - Build discipline and consistency.
    - Make better decisions.
    - Learn continuously.
    - Reflect on personal progress.
    - Remember important personal experiences.

    ## Technology Stack

    - Python
    - FastAPI
    - Streamlit
    - Groq API
    - SQLite
    - SQLAlchemy

    ## Architecture

    User Interface (Streamlit)
    
    ↓

    FastAPI Backend

    ↓

    Memory Retriever and Memory Manager

    ↓

    Groq LLM

    ↓

    SQLite Database
    """
)

st.divider()

st.info(
    "LIFEOS AI Version 1.0.0 | Personal AI Life Tutor"
)
