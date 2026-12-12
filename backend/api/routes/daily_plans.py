from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.daily_planner.daily_scheduler import DailyScheduler
from backend.database import get_db
from backend.memory.memory_retriever import MemoryRetriever
from backend.models import (
    DailyPlan,
    DailyPlanItem,
    Goal,
    GoalMilestone,
    Task,
    UserProfile,
)
from backend.schemas import (
    DailyPlanApprovalRequest,
    DailyPlanCreate,
    DailyPlanDetailResponse,
    DailyPlanItemCreate,
    DailyPlanItemResponse,
    DailyPlanItemUpdate,
    DailyPlanResponse,
)
from backend.services.daily_plan_service import (
    ALLOWED_ITEM_STATUSES,
    parse_clock,
    validate_capacity,
    validate_daily_item_update,
)


router = APIRouter()
ALLOWED_PLAN_STATUSES = {"draft", "active", "completed"}


def get_plan(db: Session, plan_id: int):
    plan = db.query(DailyPlan).filter(DailyPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Daily plan not found")
    return plan


def get_item(db: Session, plan_id: int, item_id: int):
    item = db.query(DailyPlanItem).filter(
        DailyPlanItem.id == item_id,
        DailyPlanItem.daily_plan_id == plan_id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Scheduled activity not found")
    return item


@router.post("/api/daily-plans", response_model=DailyPlanResponse)
def create_daily_plan(plan_data: DailyPlanCreate, db: Session = Depends(get_db)):
    start = parse_clock(plan_data.day_start)
    end = parse_clock(plan_data.day_end)
    if start >= end:
        raise HTTPException(status_code=400, detail="Day end time must be after day start time")
    if db.query(DailyPlan).filter(DailyPlan.plan_date == plan_data.plan_date).first():
        raise HTTPException(status_code=409, detail="A daily plan already exists for this date")
    plan = DailyPlan(
        plan_date=plan_data.plan_date,
        available_minutes=plan_data.available_minutes,
        day_start=plan_data.day_start,
        day_end=plan_data.day_end,
        status="draft",
        notes=plan_data.notes,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/api/daily-plans", response_model=list[DailyPlanResponse])
def get_daily_plans(
    plan_date: date | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(DailyPlan)
    if plan_date:
        query = query.filter(DailyPlan.plan_date == plan_date)
    if status:
        if status not in ALLOWED_PLAN_STATUSES:
            raise HTTPException(status_code=400, detail="Invalid plan status")
        query = query.filter(DailyPlan.status == status)
    return query.order_by(DailyPlan.plan_date.desc()).all()


@router.get("/api/daily-plans/{plan_id}", response_model=DailyPlanDetailResponse)
def get_daily_plan(plan_id: int, db: Session = Depends(get_db)):
    return get_plan(db, plan_id)


@router.post(
    "/api/daily-plans/{plan_id}/items",
    response_model=DailyPlanItemResponse,
)
def add_daily_plan_item(
    plan_id: int,
    item_data: DailyPlanItemCreate,
    db: Session = Depends(get_db),
):
    plan = get_plan(db, plan_id)
    if plan.status == "completed":
        raise HTTPException(status_code=400, detail="Cannot add activities to a completed plan")
    if item_data.end_time <= item_data.start_time:
        raise HTTPException(status_code=400, detail="End time must be after start time")
    if item_data.start_time.date() != plan.plan_date or item_data.end_time.date() != plan.plan_date:
        raise HTTPException(status_code=400, detail="Activity must belong to the plan date")
    if item_data.task_id is not None:
        task = db.query(Task).filter(Task.id == item_data.task_id).first()
        if not task:
            raise HTTPException(status_code=404, detail="Linked task not found")
        if task.status in {"completed", "cancelled"}:
            raise HTTPException(status_code=400, detail="Completed or cancelled tasks cannot be scheduled")

    overlap = db.query(DailyPlanItem).filter(
        DailyPlanItem.daily_plan_id == plan.id,
        DailyPlanItem.start_time < item_data.end_time,
        DailyPlanItem.end_time > item_data.start_time,
    ).first()
    if overlap:
        raise HTTPException(status_code=409, detail="This activity overlaps with another scheduled activity")

    proposed_items = list(plan.items) + [item_data]
    validate_capacity(db, plan, proposed_items)

    item = DailyPlanItem(
        daily_plan_id=plan.id,
        task_id=item_data.task_id,
        title=item_data.title.strip(),
        description=item_data.description,
        start_time=item_data.start_time,
        end_time=item_data.end_time,
        priority=item_data.priority,
        status="planned",
        ai_reason=item_data.ai_reason,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch(
    "/api/daily-plans/{plan_id}/items/{item_id}",
    response_model=DailyPlanItemResponse,
)
def update_daily_plan_item(
    plan_id: int,
    item_id: int,
    item_data: DailyPlanItemUpdate,
    db: Session = Depends(get_db),
):
    plan = get_plan(db, plan_id)
    item = get_item(db, plan_id, item_id)
    updates = item_data.model_dump(exclude_unset=True)
    new_status = updates.get("status", item.status)
    if new_status not in ALLOWED_ITEM_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid activity status")
    if "title" in updates:
        updates["title"] = updates["title"].strip()
        if not updates["title"]:
            raise HTTPException(status_code=400, detail="Activity title cannot be empty")

    if "start_time" in updates or "end_time" in updates:
        new_start, new_end = validate_daily_item_update(
            db,
            plan,
            item,
            updates,
        )
        updates["start_time"] = new_start
        updates["end_time"] = new_end

    replacement_items = []
    for existing in plan.items:
        if existing.id == item.id:
            replacement = dict(
                task_id=existing.task_id,
                title=updates.get("title", existing.title),
                start_time=updates.get("start_time", existing.start_time),
                end_time=updates.get("end_time", existing.end_time),
            )
            replacement_items.append(replacement)
        else:
            replacement_items.append(existing)
    validate_capacity(db, plan, replacement_items)

    for field, value in updates.items():
        setattr(item, field, value)
    db.commit()

    all_items = db.query(DailyPlanItem).filter(
        DailyPlanItem.daily_plan_id == plan.id
    ).all()
    if all_items and all(activity.status in {"completed", "skipped"} for activity in all_items):
        plan.status = "completed"
    elif plan.status == "completed":
        plan.status = "active"
    db.commit()
    db.refresh(item)
    return item


@router.delete("/api/daily-plans/{plan_id}/items/{item_id}")
def delete_daily_plan_item(plan_id: int, item_id: int, db: Session = Depends(get_db)):
    plan = get_plan(db, plan_id)
    item = get_item(db, plan_id, item_id)
    db.delete(item)
    db.commit()
    if plan.status == "completed":
        plan.status = "active"
        db.commit()
    return {"message": "Scheduled activity deleted successfully", "item_id": item_id}


@router.delete("/api/daily-plans/{plan_id}")
def delete_daily_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = get_plan(db, plan_id)
    db.delete(plan)
    db.commit()
    return {"message": "Daily plan deleted successfully", "plan_id": plan_id}


@router.post("/api/daily-plans/{plan_id}/generate")
def generate_ai_daily_schedule(plan_id: int, db: Session = Depends(get_db)):
    plan = get_plan(db, plan_id)
    if plan.status == "completed":
        raise HTTPException(status_code=400, detail="Cannot generate a schedule for a completed plan")
    if db.query(DailyPlanItem).filter(DailyPlanItem.daily_plan_id == plan.id).count():
        raise HTTPException(
            status_code=409,
            detail="This plan already contains activities. Delete them before generating a new suggestion.",
        )
    tasks = (
        db.query(Task)
        .filter(Task.status.in_(["pending", "in_progress"]))
        .order_by(Task.priority.desc())
        .all()
    )
    goals = (
        db.query(Goal)
        .filter(Goal.status == "active")
        .order_by(Goal.priority.desc())
        .all()
    )
    milestones = (
        db.query(GoalMilestone)
        .filter(
            GoalMilestone.goal_id.in_([goal.id for goal in goals]),
            GoalMilestone.status.in_(["pending", "in_progress"]),
        )
        .order_by(GoalMilestone.sequence)
        .all()
        if goals
        else []
    )
    memories = MemoryRetriever().retrieve(
        db,
        query="daily planning goals priorities tasks deadlines preferences constraints",
        limit=15,
    )
    profile = db.query(UserProfile).first()
    try:
        suggestion = DailyScheduler().generate_schedule(
            plan=plan,
            tasks=tasks,
            goals=goals,
            milestones=milestones,
            memories=memories,
            profile=profile,
        )
        return {
            "message": "AI daily schedule generated successfully",
            "plan_id": plan.id,
            "plan_date": plan.plan_date.isoformat(),
            "saved": False,
            "suggestion": suggestion,
        }
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="AI schedule generation failed. Please try again.",
        )


@router.post(
    "/api/daily-plans/{plan_id}/approve",
    response_model=DailyPlanDetailResponse,
)
def approve_daily_schedule(
    plan_id: int,
    payload: DailyPlanApprovalRequest,
    db: Session = Depends(get_db),
):
    plan = get_plan(db, plan_id)
    if plan.status == "completed":
        raise HTTPException(status_code=400, detail="A completed daily plan cannot be approved.")
    if plan.items:
        raise HTTPException(status_code=409, detail="This plan already contains saved activities.")
    if not payload.items:
        raise HTTPException(status_code=400, detail="At least one activity is required.")

    day_start = datetime.combine(plan.plan_date, parse_clock(plan.day_start))
    day_end = datetime.combine(plan.plan_date, parse_clock(plan.day_end))
    proposed = []
    seen_task_ids = set()
    try:
        for item in payload.items:
            start = item.start_time.replace(tzinfo=None)
            end = item.end_time.replace(tzinfo=None)
            if end <= start:
                raise HTTPException(status_code=400, detail=f"Invalid time range for: {item.title}")
            if start.date() != plan.plan_date or end.date() != plan.plan_date:
                raise HTTPException(status_code=400, detail=f"Activity must be scheduled on {plan.plan_date}.")
            if start < day_start or end > day_end:
                raise HTTPException(
                    status_code=400,
                    detail=f"Activity '{item.title}' is outside the daily time window.",
                )
            if item.task_id is not None:
                if item.task_id in seen_task_ids:
                    raise HTTPException(status_code=400, detail="The same task cannot appear more than once.")
                seen_task_ids.add(item.task_id)
                task = db.query(Task).filter(Task.id == item.task_id).first()
                if not task:
                    raise HTTPException(status_code=404, detail=f"Task {item.task_id} was not found.")
                if task.status in {"completed", "cancelled"}:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Task '{task.title}' cannot be scheduled.",
                    )
            proposed.append({
                "task_id": item.task_id,
                "title": item.title,
                "description": item.description,
                "start_time": start,
                "end_time": end,
                "priority": item.priority,
                "ai_reason": item.ai_reason,
            })

        proposed.sort(key=lambda value: value["start_time"])
        for previous, current in zip(proposed, proposed[1:]):
            if current["start_time"] < previous["end_time"]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Schedule overlap detected between '{previous['title']}' and '{current['title']}'.",
                )
        validate_capacity(db, plan, proposed)
        for item in proposed:
            db.add(DailyPlanItem(
                daily_plan_id=plan.id,
                task_id=item["task_id"],
                title=item["title"],
                description=item["description"],
                start_time=item["start_time"],
                end_time=item["end_time"],
                priority=item["priority"],
                ai_reason=item["ai_reason"],
                status="planned",
            ))
        plan.status = "active"
        db.commit()
        db.refresh(plan)
        return plan
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not approve daily schedule")
