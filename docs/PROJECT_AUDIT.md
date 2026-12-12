# LIFEOS AI - Project Audit

Audit date: 2026-12-12

Post-audit status: critical chat memory, daily scheduler, and goal profile-context defects have been corrected and covered by focused pytest regressions. SQLite foreign-key enforcement and a Streamlit dashboard have also been added. Remaining route modularization and full documentation work is incremental.

## Final Verification Status

- Backend and frontend compile successfully.
- Final pytest result: **13 passed**.
- The live FastAPI health endpoint returned `healthy`.
- OpenAPI registered **21 API paths**.
- Live reads confirmed the existing profile, task, and goal records remain accessible.
- Streamlit HTTP smoke testing previously returned status `200`.
- `.env` is the only source-matching location for the local Groq key pattern; it must remain excluded from source control.

## Phase 1 Scope

This report is a read-only repository audit. No application source code or database records were modified. The existing SQLite database location was not changed or recreated.

## Executive Summary

LIFEOS AI is a working FastAPI and Streamlit modular-in-place application with separate memory, goal intelligence, and daily planner modules, but it is not yet a clean modular monolith. Most API routes are implemented directly in `backend/main.py`, while models and schemas are consolidated in `backend/models.py` and `backend/schemas.py`.

Baseline test result: **8 pytest tests passed**. The suite is small and uneven: several memory tests are executable scripts rather than pytest test functions, and most integration and route behavior is not covered.

## Severity Classification

- **CRITICAL**: likely application failure, data loss, or security exposure.
- **HIGH**: correctness, reliability, or integrity problem.
- **MEDIUM**: maintainability or user-confusion problem.
- **LOW**: optional cleanup or cosmetic improvement.

## 1. Current Architecture

- **Backend**: Python, FastAPI, SQLAlchemy, Pydantic.
- **Frontend**: Streamlit multipage application.
- **Database**: SQLite at `data/lifeos.db`, with SQLAlchemy `create_all`.
- **AI**: Groq chat completions for tutor responses, memory extraction, goal analysis, and daily schedules.
- **Validation**: Pydantic request schemas and manual route-level validation.
- **Runtime flow**: Streamlit API helpers call FastAPI; routes query SQLAlchemy models directly and call AI modules.

The project is currently a modular-in-place monolith:

```text
frontend -> requests -> FastAPI route -> SQLAlchemy model/session -> SQLite
                         \
                          -> Groq module -> Groq API
```

## 2. Current Folder Structure

- `backend/main.py`: application setup and nearly all HTTP route implementations.
- `backend/models.py`: all SQLAlchemy entities.
- `backend/schemas.py`: most Pydantic schemas.
- `backend/database.py`: SQLAlchemy engine, session factory, and table creation.
- `backend/config.py`: Pydantic settings and environment loading.
- `backend/llm_service.py`: Groq AI Life Tutor service.
- `backend/memory/`: memory extraction, duplicate storage, and retrieval.
- `backend/goal_intelligence/`: goal-to-milestone analysis.
- `backend/daily_planner/`: daily schedule generation and break insertion.
- `backend/prompts/system_prompt.txt`: AI tutor system prompt.
- `frontend/app.py`: landing page.
- `frontend/pages/`: seven Streamlit feature pages.
- `frontend/utils/api.py`: shared HTTP API helper functions.
- `tests/`: pytest and script-style tests.
- `data/lifeos.db`: existing application database.
- `venv/`: local virtual environment and dependencies.

`docs/` did not previously exist. The virtual environment should not be committed or included in source change reviews.

## 3. Backend Responsibilities

### Confirmed

- `main.py` creates the app and executes profile, chat, memory, goal, task, and plan workflows.
- `llm_service.py` builds tutor prompts and invokes Groq.
- `memory_extractor.py` extracts structured memories from user text.
- `memory_manager.py` merges exact duplicate memories.
- `memory_retriever.py` ranks memories using token overlap, importance, and confidence.
- `goal_analyzer.py` generates milestone roadmaps and validates AI JSON.
- `daily_scheduler.py` builds scheduling context, prompts, validates schedule JSON, and adds breaks.
- `database.py` creates an SQLite engine and yields SQLAlchemy sessions.

### Responsibility Problems

- HTTP handlers contain substantial business workflows.
- Routes perform direct database access, validation, transactions, and AI orchestration.
- Goal and memory request schemas are split between `schemas.py` and `main.py`.
- `main.py` imports several modules more than once.
- Some AI modules have inconsistent method names and class constructors compared with their route call sites.

## 4. Frontend Responsibilities

- `app.py` provides a welcome/landing view.
- `1_AI_Tutor.py` provides conversations and chat.
- `2_My_Profile.py` manages profile fields.
- `3_Memory_Dashboard.py` lists, edits, and deletes memories.
- `4_About_LIFEOS.py` provides informational content.
- `5_Goal_Intelligence.py` manages goals, analysis, milestones, and goal progress.
- `6_Task_Management.py` manages task CRUD and filters.
- `7_Daily_Planner.py` creates plans, generates suggestions, approves schedules, and updates activities.

The frontend has a shared API utility, but many page and state-management patterns differ. Navigation is currently seven pages, creating overlap and fragmentation relative to the product goal of five clear areas.

## 5. Database Entities and Relationships

| Entity | Purpose | Relationships |
|---|---|---|
| `UserProfile` | Single-user profile context | None |
| `Conversation` | Chat session | One-to-many `ChatMessage`, orphan delete |
| `ChatMessage` | Individual chat message | Belongs to conversation |
| `PersonalMemory` | Long-term extracted fact | Optional source conversation reference |
| `Goal` | Long-term objective | One-to-many milestones |
| `GoalMilestone` | Goal stage | Belongs to goal; referenced by tasks |
| `Task` | Actionable work item | Optional goal and milestone links |
| `DailyPlan` | One plan per date | One-to-many plan items |
| `DailyPlanItem` | Scheduled activity | Belongs to one plan; optional task reference |

Confirmed integrity behavior:

- Daily plans have a unique date constraint.
- Goal deletion cascades to milestones.
- Conversation deletion cascades to chat messages.
- Daily plan deletion cascades to plan items.
- Task, milestone, and memory source foreign keys use `SET NULL` where declared.

Potential integrity problems:

- SQLite foreign-key enforcement is not enabled by `database.py`.
- SQLAlchemy `ondelete` behavior alone may not enforce deletes in SQLite.
- Status fields are strings with route-level allowed sets but no database constraints.
- Priority, importance, confidence, and progress ranges are only validated in some paths.
- No migration framework or migration history exists.
- `source_conversation_id` has no SQLAlchemy relationship declared.
- Task link consistency is checked in task routes, but database constraints cannot enforce it.

## 6. API Endpoint Inventory

### Health and Profile

- `GET /api/health`
- `GET /api/profile`
- `PUT /api/profile`

### Chat and Conversations

- `POST /api/chat`
- `GET /api/conversations`
- `GET /api/conversations/{conversation_id}`

### Memories

- `GET /api/memories`
- `PATCH /api/memories/{memory_id}`
- `DELETE /api/memories/{memory_id}`

### Goals

- `POST /api/goals`
- `GET /api/goals`
- `GET /api/goals/{goal_id}`
- `PATCH /api/goals/{goal_id}`
- `DELETE /api/goals/{goal_id}`
- `POST /api/goals/{goal_id}/analyze`
- `POST /api/goals/{goal_id}/milestones/approve`
- `GET /api/goals/{goal_id}/milestones`
- `PATCH /api/goals/{goal_id}/milestones/{milestone_id}`
- `DELETE /api/goals/{goal_id}/milestones/{milestone_id}`

### Tasks

- `POST /api/tasks`
- `GET /api/tasks`
- `GET /api/tasks/{task_id}`
- `PATCH /api/tasks/{task_id}`
- `DELETE /api/tasks/{task_id}`

### Daily Plans

- `POST /api/daily-plans`
- `GET /api/daily-plans`
- `GET /api/daily-plans/{plan_id}`
- `POST /api/daily-plans/{plan_id}/items`
- `PATCH /api/daily-plans/{plan_id}/items/{item_id}`
- `DELETE /api/daily-plans/{plan_id}/items/{item_id}`
- `DELETE /api/daily-plans/{plan_id}`
- `POST /api/daily-plans/{plan_id}/generate`
- `POST /api/daily-plans/{plan_id}/approve`

## 7. AI Service Inventory

| Service | Purpose | Response Handling |
|---|---|---|
| `LIFEOSAI` | Personalized chat | Groq text response |
| `MemoryExtractor` | Extract long-term facts | Groq JSON with manual validation |
| `MemoryRetriever` | Rank stored context | Deterministic lexical ranking |
| `GoalAnalyzer` | Generate milestone suggestions | Groq JSON with manual validation |
| `DailyScheduler` | Generate and validate schedule | Groq JSON plus time/overlap/limit validation |

Confirmed AI safeguards:

- Goal analysis and daily schedule generation return suggestions rather than automatically saving them.
- Memory extraction excludes ordinary facts through prompt instructions and validates categories and ranges.
- Daily schedules validate task IDs, dates, planning window, overlaps, and available minutes.
- Chat failures return a structured 502 response.

## 8. Application Data Flow

### Chat

1. Frontend sends a message.
2. FastAPI creates or retrieves a conversation.
3. User message is committed.
4. Recent history, profile, and relevant memories are loaded.
5. Groq generates an answer.
6. Assistant message is committed.
7. A separate Groq call extracts and saves memories.

### Goal Analysis

1. FastAPI loads a goal, profile, and relevant memories.
2. `GoalAnalyzer` calls Groq and validates milestone JSON.
3. Suggestions are returned without database writes.
4. Approval endpoint validates sequences and saves milestones.

### Daily Planning

1. FastAPI creates or loads a plan.
2. Pending tasks, active goals, milestones, memories, and profile are loaded.
3. `DailyScheduler` generates and validates suggestions.
4. Suggestions are returned without database writes.
5. Approval validates the complete set and inserts plan items.

## 9. Confirmed Duplicate and Dead Logic

- `backend/main.py` imports `MemoryRetriever` twice.
- `MilestoneApprovalRequest` is defined twice in `backend/schemas.py`, so the later definition replaces the earlier class.
- `urlencode` is imported twice in `frontend/utils/api.py`.
- `date` and `time` imports are duplicated or inconsistent in `backend/main.py`.
- The frontend has both profile and memory pages, while the target product vision recommends a combined personal context area.
- Goal intelligence, goal milestones, and task management are separate pages and workflows, while the target vision recommends a more unified goal/progress view.
- `frontend/app.py` says the app starts with AI Tutor, while goal and planner functionality are also central product capabilities.

No unused file was removed during this audit.

## 10. Unused, Dead, or Misplaced Code

Potential or confirmed:

- `test_memory_extractor.py`, `test_memory_manager.py`, and `test_memory_retriever.py` are script-style files whose main bodies are not collected as pytest tests.
- `frontend/pages/4_About_LIFEOS.py` is informational and not a core product capability.
- Several frontend page error handlers duplicate API call and presentation logic.
- `main.py` contains route-local helper classes and validators that should move to schemas or services.
- Model and schema modules are too broad for future maintainability.
- The virtual environment is workspace noise and should not be considered source.

## 11. Product Feature Overlap and Confusion

Confirmed overlap:

- Profile data includes `goals`, but goals are also managed as first-class database entities.
- Memory dashboard and profile page store overlapping personal context (for example interests, background, and preferences).
- Goal intelligence and task management are separate places for related work.
- Seven navigation pages create more fragmentation than the recommended five product areas.

No existing valuable feature should be removed yet; consolidation should preserve API and page access during refactoring.

## 12. Confirmed Bugs and Reliability Problems

### CRITICAL

1. **Chat memory integration uses the wrong APIs.**
   - `main.py` calls `MemoryExtractor.extract_memories(...)`, but the implemented method is `extract(...)`.
   - `main.py` calls `MemoryManager(db)`, but `MemoryManager` has no `__init__`; saving is implemented as `save_memories(db, memories, conversation_id)`.
   - This is inside chat memory extraction and can cause the post-response memory block to fail. The chat response is already saved, but extraction and duplicate storage do not execute correctly.

2. **Daily scheduler methods are not class methods.**
   - `generate_schedule` and `insert_automatic_breaks` are indented outside `DailyScheduler` in `daily_scheduler.py`.
   - The route instantiates `DailyScheduler()` and calls `scheduler.generate_schedule(...)`, so the daily schedule endpoint reaches an `AttributeError`.

3. **Goal analyzer profile context is mismatched.**
   - `GoalAnalyzer` looks for `education`, `occupation`, `bio`, but `UserProfile` exposes `background`, `goals`, `preferences`, and `constraints`.
   - As a result, real goal analysis can omit useful profile context and expose only name/interests.

### HIGH

1. **AI generation exceptions in the daily route expose internal exception text** in the HTTP 502 detail. This can expose provider or implementation details.
2. **Chat memory retrieval has print-only error handling** and chat memory extraction uses broad exception handling. Failures are not consistently observable in logs.
3. **Database foreign-key enforcement is not enabled**, despite foreign-key relationships and cascade expectations.
4. **No migration system protects existing SQLite data** if schemas change.
5. **Daily item updates do not revalidate edited times or overlaps**; status/title/priority updates can coexist with schedule integrity issues.
6. **Daily item updates do not validate capacity or planning-window boundaries** after edits.
7. **Task updates can set `goal_id` or `milestone_id` to `None`, but route logic does not clearly prevent an explicitly supplied `goal_id=None` plus a milestone mismatch from becoming inconsistent**.
8. **Approved plan status can be changed to completed automatically after all items are skipped or completed**, but skipped items may not represent successful completion.
9. **There is no app-level exception handler or structured error response model**.
10. **The chat response does not distinguish failed memory extraction in the response**, as intended fallback behavior.

### MEDIUM

1. `main.py` is approximately 1,900 lines and mixes setup, schema aliases, validation, workflows, and routes.
2. Models and schemas are single large modules instead of feature modules.
3. `MemoryRetriever` ranks all memories in memory and performs simple lexical overlap; it is not bug-prone for current size but has no proven scale behavior.
4. Memory duplicate prevention is exact-text, case-insensitive only within category; semantically duplicate memories can coexist.
5. Profile fields include a generic `goals` text field while goals are also structured entities.
6. There are no pagination or sorting contracts for several list endpoints.
7. `timezone` handling is inconsistent across SQLite DateTime fields and API datetime payloads.
8. Frontend API calls raise generic exceptions, so individual pages implement inconsistent error handling.

### LOW

1. Print statements and repeated comments create noise.
2. Frontend navigation and visual hierarchy are not consistent across pages.
3. The virtual environment is not a source module but occupies the workspace.
4. Several imports are duplicated or unused.

## 13. Security Concerns

### CRITICAL

1. **A Groq API key is present in the local `.env` file**. It must remain secret, be rotated if it has ever been committed or shared, and not appear in documentation or logs.

### HIGH

1. Internal exception text is returned by some AI endpoints.
2. No authentication or authorization is present. Since the product currently appears single-user, this is a data-isolation limitation rather than a multi-user vulnerability, but it should be addressed before deployment.
3. CORS is not explicitly configured.
4. No request size or rate limits are configured.
5. Groq responses are used only after JSON/time validation where appropriate, but chat text is stored and rendered by Streamlit without an application-specific sanitization policy.
6. Logs contain exception text and memory retrieval counts, but no API keys were found in source; secret handling is primarily dependent on `.env`.

## 14. Missing Tests

Baseline pytest collected and passed 8 tests. Existing test gaps include:

- Chat endpoint with and without a valid Groq/mock response.
- Chat conversation creation and history retrieval.
- Memory extraction API integration.
- Memory duplicate prevention through pytest (the existing memory-manager script is not collected).
- Memory retrieval ranking (the existing script is not collected).
- Goal create/update/delete/list behavior.
- Goal status and progress validation.
- Milestone approval, sequence uniqueness, and target-date calculation.
- Milestone status transitions.
- Task update and relationship consistency.
- Task scheduled-date/due-date validation.
- Daily plan creation and duplicate-date behavior.
- Daily item overlap, capacity, date, and time-window validation.
- Daily schedule generation with mocked Groq.
- Schedule generation with no tasks and with completed/cancelled tasks.
- Schedule break insertion.
- Daily plan approval rollback behavior.
- Foreign-key enforcement.
- Frontend API integration and key Streamlit empty/error states.
- Database persistence across app startup.
- Missing or invalid Groq API-key startup behavior.
- Groq timeout, malformed JSON, empty response, and provider failure behavior.

## 15. Recommended Changes Ranked by Priority

### Priority 1 - Critical correctness and safety

1. Fix `MemoryExtractor`/`MemoryManager` API mismatches before adding chat integration changes.
2. Fix `DailyScheduler` indentation and verify it with a mocked Groq schedule test.
3. Fix goal analyzer profile field mapping.
4. Confirm `.env` is excluded from version control and rotate the exposed key if necessary.
5. Add SQLite foreign-key enforcement and test cascade behavior.

### Priority 2 - Backend modularization

1. Split `main.py` routes into feature routers.
2. Move chat, profile, goal, task, and daily-plan workflows into services.
3. Split models and schemas into feature modules.
4. Establish Pydantic response models for memory and goal routes.
5. Replace broad route exceptions with consistent FastAPI exception handlers.

### Priority 3 - Reliability and test safety

1. Convert script-style memory tests into pytest tests.
2. Mock all Groq calls in tests.
3. Add endpoint integration tests with isolated temporary SQLite databases.
4. Add transaction and rollback tests.
5. Add structured logging and remove print debugging.
6. Add plan-item edit revalidation and overlap/capacity checks.

### Priority 4 - Product simplification

1. Consolidate profile and memory into one context area.
2. Consolidate goals, milestones, and tasks into one goal/progress area.
3. Add a meaningful dashboard with real database metrics.
4. Reduce navigation to Dashboard, Profile & Memory, Goals & Progress, Daily Planner, and AI Tutor.
5. Preserve existing pages as redirects or compatibility wrappers during the transition.

### Priority 5 - Data and maintenance

1. Introduce migrations only if a schema change is later approved.
2. Standardize DateTime, status, and range validation.
3. Define allowed statuses and ranges centrally.
4. Add API pagination and filtering where result sizes justify it.
5. Remove duplicate imports and comments only after tests are in place.

## Baseline Test Record

Command:

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

Result: **8 passed, 3 warnings**.

Warnings:

- FastAPI/Starlette deprecated `on_event("startup")` usage.
- Starlette `TestClient` emits a deprecation warning from the installed dependency versions.

The passing baseline does not verify the chat memory block or daily scheduler integration because they lack focused endpoint tests.
