# LIFEOS AI API Reference

Base URL: `http://127.0.0.1:8000`

## Health and Profile

- `GET /api/health`
- `GET /api/profile`
- `PUT /api/profile`

## Conversations and Chat

- `POST /api/chat`
- `GET /api/conversations`
- `GET /api/conversations/{conversation_id}`

Chat requests contain `message` and optional `conversation_id`.

## Memories

- `GET /api/memories`
- `PATCH /api/memories/{memory_id}`
- `DELETE /api/memories/{memory_id}`

## Goals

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

Goal analysis and milestone roadmaps are suggestions until approved.

## Tasks

- `POST /api/tasks`
- `GET /api/tasks`
- `GET /api/tasks/{task_id}`
- `PATCH /api/tasks/{task_id}`
- `DELETE /api/tasks/{task_id}`

## Daily Plans

- `POST /api/daily-plans`
- `GET /api/daily-plans`
- `GET /api/daily-plans/{plan_id}`
- `POST /api/daily-plans/{plan_id}/items`
- `PATCH /api/daily-plans/{plan_id}/items/{item_id}`
- `DELETE /api/daily-plans/{plan_id}/items/{item_id}`
- `DELETE /api/daily-plans/{plan_id}`
- `POST /api/daily-plans/{plan_id}/generate`
- `POST /api/daily-plans/{plan_id}/approve`

Generated daily schedules are suggestions. Approval is the explicit save operation.
