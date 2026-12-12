from datetime import date

from sqlalchemy.orm import Session

from backend.memory.memory_retriever import MemoryRetriever
from backend.models import (
    DailyPlan,
    Goal,
    GoalMilestone,
    Task,
)


def build_chat_context(db: Session, message: str) -> dict:
    memories = MemoryRetriever().retrieve(db=db, query=message, limit=15)

    active_goals = (
        db.query(Goal)
        .filter(Goal.status == "active")
        .order_by(Goal.priority.desc())
        .all()
    )

    goal_ids = [goal.id for goal in active_goals]
    milestones = (
        db.query(GoalMilestone)
        .filter(
            GoalMilestone.goal_id.in_(goal_ids),
            GoalMilestone.status.in_(["pending", "in_progress"]),
        )
        .order_by(GoalMilestone.sequence)
        .all()
        if goal_ids
        else []
    )

    tasks = (
        db.query(Task)
        .filter(Task.status.in_(["pending", "in_progress"]))
        .order_by(Task.priority.desc(), Task.due_date.asc())
        .all()
    )

    today_plan = (
        db.query(DailyPlan)
        .filter(DailyPlan.plan_date == date.today())
        .first()
    )

    return {
        "memories": memories,
        "active_goals": [
            {
                "id": goal.id,
                "title": goal.title,
                "progress": goal.progress,
                "target_date": goal.target_date.isoformat() if goal.target_date else None,
            }
            for goal in active_goals
        ],
        "active_milestones": [
            {
                "id": milestone.id,
                "goal_id": milestone.goal_id,
                "title": milestone.title,
                "status": milestone.status,
                "target_date": (
                    milestone.target_date.isoformat()
                    if milestone.target_date
                    else None
                ),
            }
            for milestone in milestones
        ],
        "pending_tasks": [
            {
                "id": task.id,
                "title": task.title,
                "status": task.status,
                "priority": task.priority,
                "goal_id": task.goal_id,
                "milestone_id": task.milestone_id,
                "due_date": task.due_date.isoformat() if task.due_date else None,
                "estimated_minutes": task.estimated_minutes,
            }
            for task in tasks
        ],
        "today_plan": {
            "id": today_plan.id,
            "status": today_plan.status,
            "available_minutes": today_plan.available_minutes,
            "day_start": today_plan.day_start,
            "day_end": today_plan.day_end,
        } if today_plan else None,
    }
