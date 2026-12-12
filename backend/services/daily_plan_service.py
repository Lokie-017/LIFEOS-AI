from datetime import datetime, time

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.models import DailyPlanItem


ALLOWED_ITEM_STATUSES = {"planned", "in_progress", "completed", "skipped"}


def parse_clock(value: str) -> time:
    try:
        return time.fromisoformat(value)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Time must use HH:MM format")


def is_rest_break(item) -> bool:
    if isinstance(item, dict):
        return (
            item.get("task_id") is None
            and item.get("title") == "Short Rest Break"
        )
    return (
        getattr(item, "task_id", None) is None
        and getattr(item, "title", "") == "Short Rest Break"
    )


def work_minutes(items) -> int:
    total = 0
    for item in items:
        if is_rest_break(item):
            continue
        if isinstance(item, dict):
            start = item.get("start_time")
            end = item.get("end_time")
        else:
            start = getattr(item, "start_time", None)
            end = getattr(item, "end_time", None)

        if isinstance(start, str):
            start = datetime.fromisoformat(start)
        if isinstance(end, str):
            end = datetime.fromisoformat(end)

        if start is not None and end is not None:
            try:
                total += int((end - start).total_seconds() / 60)
            except (TypeError, ValueError):
                continue
    return total


def validate_daily_item_update(
    db: Session,
    plan,
    item,
    updates: dict,
) -> tuple[datetime | None, datetime | None]:
    new_start = updates.get("start_time", item.start_time)
    new_end = updates.get("end_time", item.end_time)

    if new_start is not None:
        new_start = new_start.replace(tzinfo=None)
    if new_end is not None:
        new_end = new_end.replace(tzinfo=None)

    if new_end <= new_start:
        raise HTTPException(status_code=400, detail="End time must be after start time")

    if new_start.date() != plan.plan_date or new_end.date() != plan.plan_date:
        raise HTTPException(status_code=400, detail="Activity must belong to the plan date")

    day_start = datetime.combine(
        plan.plan_date,
        parse_clock(plan.day_start),
    )
    day_end = datetime.combine(
        plan.plan_date,
        parse_clock(plan.day_end),
    )
    if new_start < day_start or new_end > day_end:
        raise HTTPException(
            status_code=400,
            detail="Activity is outside the daily planning window",
        )

    overlap = (
        db.query(DailyPlanItem)
        .filter(
            DailyPlanItem.daily_plan_id == plan.id,
            DailyPlanItem.id != item.id,
            DailyPlanItem.start_time < new_end,
            DailyPlanItem.end_time > new_start,
        )
        .first()
    )
    if overlap:
        raise HTTPException(
            status_code=409,
            detail="This activity overlaps with another scheduled activity",
        )

    return new_start, new_end


def validate_capacity(db: Session, plan, replacement_items) -> None:
    total = work_minutes(replacement_items)
    if total > plan.available_minutes:
        raise HTTPException(
            status_code=400,
            detail="Scheduled activities exceed available minutes",
        )
