from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from backend.models import (
    DailyPlan,
    DailyPlanItem,
    Goal,
    GoalMilestone,
    Task,
)


def build_weekly_review(db: Session, week_start: date) -> dict:
    week_end = week_start + timedelta(days=6)
    week_start_time = datetime.combine(week_start, datetime.min.time())
    week_end_time = datetime.combine(week_end, datetime.max.time())

    tasks = (
        db.query(Task)
        .filter(
            Task.created_at >= week_start_time,
            Task.created_at <= week_end_time,
        )
        .all()
    )

    completed_tasks = [task for task in tasks if task.status == "completed"]
    overdue_tasks = [
        task for task in tasks
        if (
            task.status in {"pending", "in_progress"}
            and task.due_date is not None
            and task.due_date < date.today()
        )
    ]

    milestones = (
        db.query(GoalMilestone)
        .filter(
            GoalMilestone.completed_at >= week_start_time,
            GoalMilestone.completed_at <= week_end_time,
        )
        .all()
    )

    plans = (
        db.query(DailyPlan)
        .filter(
            DailyPlan.plan_date >= week_start,
            DailyPlan.plan_date <= week_end,
        )
        .all()
    )
    plan_ids = [plan.id for plan in plans]
    activities = (
        db.query(DailyPlanItem)
        .filter(DailyPlanItem.daily_plan_id.in_(plan_ids))
        .all()
        if plan_ids
        else []
    )
    completed_activities = [
        activity for activity in activities
        if activity.status == "completed"
    ]

    goals = db.query(Goal).all()
    active_goals = [goal for goal in goals if goal.status == "active"]

    obstacles = []
    if overdue_tasks:
        obstacles.append(f"{len(overdue_tasks)} tasks remain overdue.")
    if not completed_tasks:
        obstacles.append("No tasks were completed in this period.")

    return {
        "week_start": week_start.isoformat(),
        "week_end": week_end.isoformat(),
        "tasks_created": len(tasks),
        "tasks_completed": len(completed_tasks),
        "tasks_overdue": len(overdue_tasks),
        "milestones_completed": len(milestones),
        "active_goals": len(active_goals),
        "plans_created": len(plans),
        "activities_completed": len(completed_activities),
        "activities_total": len(activities),
        "obstacles": obstacles,
    }
