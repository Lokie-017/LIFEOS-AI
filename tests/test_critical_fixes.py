from datetime import date, datetime, timedelta
from types import SimpleNamespace

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base
from backend import models
from backend.daily_planner.daily_scheduler import DailyScheduler
from backend.goal_intelligence.goal_analyzer import GoalAnalyzer
from backend.memory.memory_manager import MemoryManager
from backend.memory.memory_extractor import MemoryExtractor
from backend.llm_service import LIFEOSAI
from backend.services.daily_plan_service import (
    validate_daily_item_update,
    validate_capacity,
    work_minutes,
)
from fastapi import HTTPException


def test_memory_manager_accepts_database_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine)
    db = TestSession()

    try:
        memory_manager = MemoryManager()
        saved = memory_manager.save_memories(
            db=db,
            memories=[
                {
                    "category": "skill",
                    "content": "Knows Python",
                    "importance": 4,
                    "confidence": 90,
                }
            ],
            conversation_id=None,
        )
        assert len(saved) == 1
        assert db.query(models.PersonalMemory).count() == 1
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_daily_scheduler_is_callable_and_validates_mock_response():
    scheduler = DailyScheduler()

    class FakeCompletions:
        def create(self, **kwargs):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content='''{
                                "daily_summary": "A focused plan",
                                "strategy": "Complete the highest-priority task",
                                "total_scheduled_minutes": 60,
                                "activities": [{
                                    "task_id": 7,
                                    "title": "ignored title",
                                    "description": "Work session",
                                    "start_time": "2026-12-12T09:00:00",
                                    "end_time": "2026-12-12T10:00:00",
                                    "priority": 5,
                                    "ai_reason": "High priority"
                                }]
                            }'''
                        )
                    )
                ]
            )

    scheduler.client = SimpleNamespace(
        chat=SimpleNamespace(completions=FakeCompletions())
    )

    plan = SimpleNamespace(
        plan_date=date(2026, 12, 12),
        available_minutes=60,
        day_start="08:00",
        day_end="18:00",
    )
    task = SimpleNamespace(
        id=7,
        title="Build LIFEOS",
        description="Implement the feature",
        category="project",
        priority=5,
        status="pending",
        goal_id=None,
        milestone_id=None,
        due_date=None,
        estimated_minutes=60,
    )

    result = scheduler.generate_schedule(
        plan=plan,
        tasks=[task],
        goals=[],
        milestones=[],
        memories=[],
        profile=None,
    )

    assert result["activities"][0]["task_id"] == 7
    assert result["activities"][0]["title"] == "Build LIFEOS"
    assert result["total_scheduled_minutes"] == 60


def test_goal_analyzer_uses_real_profile_fields():
    analyzer = GoalAnalyzer()
    profile = SimpleNamespace(
        name="Alex",
        background="Computer science student",
        interests="AI",
        goals="Become an AI engineer",
        preferences="Practical learning",
        constraints="Limited time",
    )

    context = analyzer._build_context(
        goal=SimpleNamespace(
            title="Learn AI",
            description="Build practical AI projects",
            category="career",
            priority=5,
            start_date=None,
            target_date=None,
        ),
        profile=profile,
        memories=[],
    )

    assert context["profile"]["background"] == "Computer science student"
    assert context["profile"]["preferences"] == "Practical learning"


def test_memory_extractor_returns_empty_for_malformed_json():
    extractor = MemoryExtractor()

    class FakeCompletions:
        def create(self, **kwargs):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="not json")
                    )
                ]
            )

    extractor.client = SimpleNamespace(
        chat=SimpleNamespace(completions=FakeCompletions())
    )

    assert extractor.extract("I prefer practical learning") == []


def test_lifeos_ai_rejects_empty_response():
    ai = LIFEOSAI()

    class FakeCompletions:
        def create(self, **kwargs):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="")
                    )
                ]
            )

    ai.client = SimpleNamespace(
        chat=SimpleNamespace(completions=FakeCompletions())
    )

    try:
        ai.generate_response(messages=[], profile=None, memories=[])
    except RuntimeError as error:
        assert "empty response" in str(error)
    else:
        raise AssertionError("Expected an empty-response RuntimeError")


def _daily_plan_test_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine)
    db = TestSession()
    plan = models.DailyPlan(
        plan_date=date(2026, 12, 12),
        available_minutes=60,
        day_start="08:00",
        day_end="18:00",
        status="draft",
        notes="",
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return engine, db, plan


def test_daily_item_edit_rejects_window_and_overlap():
    engine, db, plan = _daily_plan_test_session()
    first = models.DailyPlanItem(
        daily_plan_id=plan.id,
        title="First work",
        start_time=datetime(2026, 12, 12, 9, 0),
        end_time=datetime(2026, 12, 12, 10, 0),
        task_id=None,
        status="planned",
    )
    second = models.DailyPlanItem(
        daily_plan_id=plan.id,
        title="Second work",
        start_time=datetime(2026, 12, 12, 10, 0),
        end_time=datetime(2026, 12, 12, 11, 0),
        task_id=None,
        status="planned",
    )
    db.add_all([first, second])
    db.commit()
    db.refresh(first)
    db.refresh(second)

    try:
        try:
            validate_daily_item_update(
                db,
                plan,
                second,
                {
                    "start_time": datetime(2026, 12, 12, 7, 0),
                    "end_time": datetime(2026, 12, 12, 8, 0),
                },
            )
        except HTTPException as error:
            assert error.status_code == 400
            assert "planning window" in error.detail
        else:
            raise AssertionError("Expected planning-window validation failure")

        try:
            validate_daily_item_update(
                db,
                plan,
                second,
                {
                    "start_time": datetime(2026, 12, 12, 9, 30),
                    "end_time": datetime(2026, 12, 12, 10, 30),
                },
            )
        except HTTPException as error:
            assert error.status_code == 409
        else:
            raise AssertionError("Expected overlap validation failure")
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_daily_capacity_excludes_only_rest_break():
    rest = SimpleNamespace(
        task_id=None,
        title="Short Rest Break",
        start_time=datetime(2026, 12, 12, 10, 0),
        end_time=datetime(2026, 12, 12, 10, 10),
    )
    work = SimpleNamespace(
        task_id=None,
        title="Review notes",
        start_time=datetime(2026, 12, 12, 9, 0),
        end_time=datetime(2026, 12, 12, 10, 0),
    )

    assert work_minutes([rest, work]) == 60

    engine, db, plan = _daily_plan_test_session()
    plan.available_minutes = 60
    try:
        validate_capacity(db, plan, [rest, work])

        too_much_work = SimpleNamespace(
            task_id=1,
            title="Over capacity",
            start_time=datetime(2026, 12, 12, 9, 0),
            end_time=datetime(2026, 12, 12, 10, 1),
        )
        try:
            validate_capacity(db, plan, [rest, too_much_work])
        except HTTPException as error:
            assert error.status_code == 400
        else:
            raise AssertionError("Expected capacity validation failure")
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
