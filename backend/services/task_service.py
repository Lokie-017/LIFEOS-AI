from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.models import Goal, GoalMilestone


ALLOWED_TASK_STATUSES = {"pending", "in_progress", "completed", "cancelled"}


def validate_task_status(status: str) -> None:
    if status not in ALLOWED_TASK_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="Invalid task status. Use pending, in_progress, completed, or cancelled.",
        )


def validate_task_links(
    db: Session,
    goal_id: int | None,
    milestone_id: int | None,
) -> int | None:
    if goal_id is not None:
        if not db.query(Goal).filter(Goal.id == goal_id).first():
            raise HTTPException(status_code=404, detail="Goal not found")

    if milestone_id is not None:
        milestone = (
            db.query(GoalMilestone)
            .filter(GoalMilestone.id == milestone_id)
            .first()
        )
        if not milestone:
            raise HTTPException(status_code=404, detail="Milestone not found")
        if goal_id is not None and milestone.goal_id != goal_id:
            raise HTTPException(
                status_code=400,
                detail="Milestone does not belong to the selected goal",
            )
        if goal_id is None:
            goal_id = milestone.goal_id

    return goal_id
