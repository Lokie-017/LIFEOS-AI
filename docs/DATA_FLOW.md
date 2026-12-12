    # LIFEOS AI Data Flow

    ## Chat

    1. Streamlit sends a message and optional conversation ID.
    2. FastAPI validates the request.
    3. The conversation and user message are saved.
    4. Recent conversation messages, profile, and relevant memories are loaded.
       Relevant active goals, milestones, pending tasks, and today's plan are also selected by the chat context service.
    5. Groq generates the tutor response.
    6. The assistant message is saved.
    7. The user message is processed separately for memory extraction and duplicate-safe storage.

    ## Goals

    1. A goal is stored with goal metadata and status.
    2. Goal analysis loads profile context and relevant memories.
    3. Groq returns milestone suggestions.
    4. The suggestion is not saved automatically.
    5. The approval endpoint validates and persists selected milestones.

    ## Tasks

    Tasks may belong to a goal and milestone. Task routes validate status and ensure milestone-to-goal consistency.

    ## Daily Planning

    1. A plan is created for a unique date.
    2. FastAPI loads pending tasks, active goals, active milestones, profile, and memories.
    3. Groq returns suggested activities.
    4. The scheduler validates IDs, dates, planning windows, overlaps, and available time.
    5. The suggestion is returned as unsaved output.
    6. Approval validates every activity and saves them as planned items.
