from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Goal, Task
from backend.services.goal_service import refresh_goal_progress
from backend.schemas import TaskCreate, TaskUpdate, TaskResponse
from backend.services.task_service import (
    validate_task_links,
    validate_task_status,
)


router = APIRouter()


@router.post("/api/tasks", response_model=TaskResponse)
def create_task(task_data: TaskCreate, db: Session = Depends(get_db)):
    validate_task_status(task_data.status)
    if task_data.scheduled_date and task_data.due_date:
        if task_data.scheduled_date > task_data.due_date:
            raise HTTPException(
                status_code=400,
                detail="Scheduled date cannot be after due date",
            )
    goal_id = validate_task_links(db, task_data.goal_id, task_data.milestone_id)
    task = Task(
        title=task_data.title.strip(),
        description=task_data.description,
        category=task_data.category,
        priority=task_data.priority,
        status=task_data.status,
        goal_id=goal_id,
        milestone_id=task_data.milestone_id,
        scheduled_date=task_data.scheduled_date,
        due_date=task_data.due_date,
        estimated_minutes=task_data.estimated_minutes,
        actual_minutes=0,
        completed_at=datetime.now(timezone.utc) if task_data.status == "completed" else None,
    )
    db.add(task)
    db.commit()
    goal_ids = {old_goal_id, task.goal_id}
    for goal_id in goal_ids:
        if goal_id is not None:
            goal = db.query(Goal).filter(Goal.id == goal_id).first()
            if goal:
                refresh_goal_progress(db, goal)
    db.refresh(task)
    return task


@router.get("/api/tasks", response_model=list[TaskResponse])
def get_tasks(
    status: str | None = None,
    goal_id: int | None = None,
    milestone_id: int | None = None,
    scheduled_date: date | None = None,
    due_date: date | None = None,
    search: str | None = None,
    sort: str = "created_desc",
    db: Session = Depends(get_db),
):
    query = db.query(Task)
    if status:
        validate_task_status(status)
        query = query.filter(Task.status == status)
    if goal_id is not None:
        query = query.filter(Task.goal_id == goal_id)
    if milestone_id is not None:
        query = query.filter(Task.milestone_id == milestone_id)
    if scheduled_date:
        query = query.filter(Task.scheduled_date == scheduled_date)
    if due_date:
        query = query.filter(Task.due_date == due_date)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            Task.title.ilike(pattern)
            | Task.description.ilike(pattern)
        )

    sort_options = {
        "created_desc": Task.created_at.desc(),
        "created_asc": Task.created_at.asc(),
        "due_asc": Task.due_date.asc(),
        "due_desc": Task.due_date.desc(),
        "priority_desc": Task.priority.desc(),
        "priority_asc": Task.priority.asc(),
    }
    return query.order_by(sort_options.get(sort, Task.created_at.desc())).all()


@router.get("/api/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    old_goal_id = task.goal_id
    return task


@router.patch("/api/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_data: TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    updates = task_data.model_dump(exclude_unset=True)
    new_status = updates.get("status", task.status)
    validate_task_status(new_status)
    new_goal_id = updates.get("goal_id", task.goal_id)
    new_milestone_id = updates.get("milestone_id", task.milestone_id)
    new_scheduled = updates.get("scheduled_date", task.scheduled_date)
    new_due = updates.get("due_date", task.due_date)
    if new_scheduled and new_due and new_scheduled > new_due:
        raise HTTPException(
            status_code=400,
            detail="Scheduled date cannot be after due date",
        )
    new_goal_id = validate_task_links(db, new_goal_id, new_milestone_id)
    updates["goal_id"] = new_goal_id
    for field, value in updates.items():
        setattr(task, field, value)
    if new_status == "completed":
        if task.completed_at is None:
            task.completed_at = datetime.now(timezone.utc)
    else:
        task.completed_at = None
    db.commit()
    db.refresh(task)
    return task


@router.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    goal_id = task.goal_id
    db.delete(task)
    db.commit()
    if goal_id:
        goal = db.query(Goal).filter(Goal.id == goal_id).first()
        if goal:
            refresh_goal_progress(db, goal)
    return {"message": "Task deleted successfully", "task_id": task_id}
