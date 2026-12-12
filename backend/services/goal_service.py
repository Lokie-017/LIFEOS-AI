from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.models import Goal, GoalMilestone, Task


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


def calculate_goal_progress(db: Session, goal: Goal) -> int:
    milestones = (
        db.query(GoalMilestone)
        .filter(GoalMilestone.goal_id == goal.id)
        .all()
    )
    if milestones:
        completed = sum(
            1 for milestone in milestones
            if milestone.status == "completed"
        )
        return round(completed * 100 / len(milestones))

    tasks = (
        db.query(Task)
        .filter(Task.goal_id == goal.id)
        .all()
    )
    if not tasks:
        return goal.progress
    completed = sum(
        1 for task in tasks
        if task.status == "completed"
    )
    return round(completed * 100 / len(tasks))


def refresh_goal_progress(db: Session, goal: Goal) -> int:
    goal.progress = calculate_goal_progress(db, goal)
    db.commit()
    db.refresh(goal)
    return goal.progress
