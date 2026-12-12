from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.goal_intelligence.goal_analyzer import GoalAnalyzer
from backend.memory.memory_retriever import MemoryRetriever
from backend.models import Goal, GoalMilestone, UserProfile
from backend.schemas import (
    GoalCreate,
    GoalUpdate,
    MilestoneApprovalRequest,
    MilestoneResponse,
    MilestoneUpdate,
)
from backend.services.goal_service import (
    ALLOWED_GOAL_STATUSES,
    goal_to_dict,
    refresh_goal_progress,
    validate_goal_status,
)


router = APIRouter()


@router.post("/api/goals", status_code=201)
def create_goal(data: GoalCreate, db: Session = Depends(get_db)):
    title = data.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Goal title cannot be empty")
    validate_goal_status(data.status)
    if data.start_date and data.target_date and data.target_date < data.start_date:
        raise HTTPException(status_code=400, detail="Target date cannot be before start date")
    goal = Goal(
        title=title,
        description=data.description,
        category=data.category.strip() or "personal",
        priority=data.priority,
        status=data.status,
        start_date=data.start_date,
        target_date=data.target_date,
        progress=data.progress,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {"message": "Goal created successfully", "goal": goal_to_dict(goal)}


@router.get("/api/goals")
def list_goals(status: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Goal)
    if status:
        validate_goal_status(status)
        query = query.filter(Goal.status == status)
    goals = query.order_by(Goal.priority.desc(), Goal.created_at.desc()).all()
    return {"total": len(goals), "goals": [goal_to_dict(goal) for goal in goals]}


@router.get("/api/goals/{goal_id}")
def get_goal(goal_id: int, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    return goal_to_dict(goal)


@router.patch("/api/goals/{goal_id}")
def update_goal(goal_id: int, data: GoalUpdate, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No update fields provided")
    if "title" in updates:
        if not updates["title"] or not updates["title"].strip():
            raise HTTPException(status_code=400, detail="Goal title cannot be empty")
        updates["title"] = updates["title"].strip()
    if "category" in updates:
        if updates["category"] is None:
            raise HTTPException(status_code=400, detail="Category cannot be null")
        updates["category"] = updates["category"].strip() or "personal"
    if "status" in updates:
        validate_goal_status(updates["status"])
    if "description" in updates and updates["description"] is None:
        updates["description"] = ""
    if "progress" in updates and updates["progress"] is None:
        raise HTTPException(status_code=400, detail="Progress cannot be null")
    if "priority" in updates and updates["priority"] is None:
        raise HTTPException(status_code=400, detail="Priority cannot be null")
    new_start = updates.get("start_date", goal.start_date)
    new_target = updates.get("target_date", goal.target_date)
    if new_start and new_target and new_target < new_start:
        raise HTTPException(status_code=400, detail="Target date cannot be before start date")
    for field, value in updates.items():
        setattr(goal, field, value)
    db.commit()
    db.refresh(goal)
    return {"message": "Goal updated successfully", "goal": goal_to_dict(goal)}


@router.delete("/api/goals/{goal_id}")
def delete_goal(goal_id: int, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    db.delete(goal)
    db.commit()
    return {"message": "Goal deleted successfully", "goal_id": goal_id}


@router.post("/api/goals/{goal_id}/analyze")
def analyze_goal(goal_id: int, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    profile = db.query(UserProfile).first()
    memories = MemoryRetriever().retrieve(
        db,
        query=f"{goal.title} {goal.description or ''}",
        limit=15,
    )
    try:
        analysis = GoalAnalyzer().analyze_goal(
            goal=goal,
            profile=profile,
            memories=memories,
        )
        return {
            "success": True,
            "goal_id": goal.id,
            "goal_title": goal.title,
            "analysis": analysis,
            "saved_to_database": False,
            "message": "AI milestone roadmap generated successfully. Review it before saving.",
        }
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to generate the goal roadmap. Please try again.",
        )


@router.post("/api/goals/{goal_id}/milestones/approve")
def approve_goal_milestones(
    goal_id: int,
    request: MilestoneApprovalRequest,
    db: Session = Depends(get_db),
):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    if goal.status != "active":
        raise HTTPException(
            status_code=400,
            detail="Milestones can only be added to active goals.",
        )
    existing_count = db.query(GoalMilestone).filter(
        GoalMilestone.goal_id == goal_id
    ).count()
    if existing_count:
        raise HTTPException(
            status_code=409,
            detail="This goal already has milestones. Delete or manage them before approving another roadmap.",
        )
    sequences = [item.sequence for item in request.milestones]
    if len(sequences) != len(set(sequences)):
        raise HTTPException(
            status_code=400,
            detail="Milestone sequence numbers must be unique.",
        )
    start_date = goal.start_date or date.today()
    try:
        milestones = [
            GoalMilestone(
                goal_id=goal_id,
                title=item.title.strip(),
                description=item.description.strip(),
                sequence=item.sequence,
                status="pending",
                target_date=start_date + timedelta(days=item.suggested_days_from_start),
            )
            for item in sorted(request.milestones, key=lambda value: value.sequence)
        ]
        db.add_all(milestones)
        db.commit()
        refresh_goal_progress(db, goal)
        for milestone in milestones:
            db.refresh(milestone)
        return {
            "success": True,
            "goal_id": goal_id,
            "saved_count": len(milestones),
            "milestones": [
                MilestoneResponse.model_validate(m).model_dump()
                for m in milestones
            ],
            "message": "Approved milestones saved successfully.",
        }
    except Exception:
        db.rollback()
        raise


@router.get("/api/goals/{goal_id}/milestones", response_model=list[MilestoneResponse])
def get_goal_milestones(goal_id: int, db: Session = Depends(get_db)):
    if not db.query(Goal).filter(Goal.id == goal_id).first():
        raise HTTPException(status_code=404, detail="Goal not found.")
    return (
        db.query(GoalMilestone)
        .filter(GoalMilestone.goal_id == goal_id)
        .order_by(GoalMilestone.sequence)
        .all()
    )


@router.patch(
    "/api/goals/{goal_id}/milestones/{milestone_id}",
    response_model=MilestoneResponse,
)
def update_goal_milestone(
    goal_id: int,
    milestone_id: int,
    request: MilestoneUpdate,
    db: Session = Depends(get_db),
):
    milestone = db.query(GoalMilestone).filter(
        GoalMilestone.id == milestone_id,
        GoalMilestone.goal_id == goal_id,
    ).first()
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found.")
    updates = request.model_dump(exclude_unset=True)
    if "status" in updates:
        if updates["status"] not in {"pending", "in_progress", "completed", "skipped"}:
            raise HTTPException(status_code=400, detail="Invalid milestone status.")
        milestone.completed_at = (
            datetime.now(timezone.utc)
            if updates["status"] == "completed"
            else None
        )
    if "title" in updates and updates["title"] is not None:
        updates["title"] = updates["title"].strip()
        if not updates["title"]:
            raise HTTPException(status_code=400, detail="Milestone title cannot be empty.")
    for field, value in updates.items():
        setattr(milestone, field, value)
    db.commit()
    refresh_goal_progress(db, milestone.goal)
    db.refresh(milestone)
    return milestone


@router.delete("/api/goals/{goal_id}/milestones/{milestone_id}")
def delete_goal_milestone(goal_id: int, milestone_id: int, db: Session = Depends(get_db)):
    milestone = db.query(GoalMilestone).filter(
        GoalMilestone.id == milestone_id,
        GoalMilestone.goal_id == goal_id,
    ).first()
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found.")
    db.delete(milestone)
    db.commit()
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if goal:
        refresh_goal_progress(db, goal)
    return {"success": True, "message": "Milestone deleted successfully."}
