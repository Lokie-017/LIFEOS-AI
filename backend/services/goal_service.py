from fastapi import HTTPException


ALLOWED_GOAL_STATUSES = {"active", "completed", "paused", "cancelled"}


def validate_goal_status(status: str) -> None:
    if status not in ALLOWED_GOAL_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid goal status")


def goal_to_dict(goal) -> dict:
    return {
        "id": goal.id,
        "title": goal.title,
        "description": goal.description,
        "category": goal.category,
        "priority": goal.priority,
        "status": goal.status,
        "start_date": goal.start_date,
        "target_date": goal.target_date,
        "progress": goal.progress,
        "created_at": goal.created_at,
        "updated_at": goal.updated_at,
    }
