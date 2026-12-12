
from datetime import date, datetime, timedelta, timezone

from backend.database import create_database, SessionLocal
from backend.models import DailyPlan, DailyPlanItem


def test_daily_planner_model():
    create_database()

    db = SessionLocal()

    try:
        today = date.today()

        # Remove an earlier test record if it exists.
        existing = (
            db.query(DailyPlan)
            .filter(DailyPlan.plan_date == today)
            .first()
        )

        if existing:
            db.delete(existing)
            db.commit()

        # Create a daily plan.
        plan = DailyPlan(
            plan_date=today,
            available_minutes=360,
            day_start="06:00",
            day_end="22:00",
            status="draft",
            notes="Focus on learning and project work",
        )

        db.add(plan)
        db.commit()
        db.refresh(plan)

        assert plan.id is not None
        assert plan.available_minutes == 360
        assert plan.status == "draft"

        print("DAILY PLAN CREATION: PASSED")

        # Create a scheduled activity.
        start = datetime.now(timezone.utc).replace(
            hour=9, minute=0, second=0, microsecond=0
        )
        end = start + timedelta(minutes=60)

        item = DailyPlanItem(
            daily_plan_id=plan.id,
            title="Learn Python",
            description="Practise Python functions",
            start_time=start,
            end_time=end,
            priority=5,
            status="planned",
            ai_reason="Important for the user's learning goal",
        )

        db.add(item)
        db.commit()
        db.refresh(item)

        assert item.id is not None
        assert item.daily_plan_id == plan.id
        assert item.title == "Learn Python"
        assert item.priority == 5

        print("SCHEDULED ITEM CREATION: PASSED")

        # Test the relationship.
        db.refresh(plan)

        assert len(plan.items) == 1
        assert plan.items[0].title == "Learn Python"

        print("PLAN-ITEM RELATIONSHIP: PASSED")

        # Test cascade deletion.
        db.delete(plan)
        db.commit()

        remaining = (
            db.query(DailyPlanItem)
            .filter(DailyPlanItem.id == item.id)
            .first()
        )

        assert remaining is None

        print("CASCADE DELETION: PASSED")
        print("\nALL DAILY PLANNER MODEL TESTS PASSED!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    test_daily_planner_model()
