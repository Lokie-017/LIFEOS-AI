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
from backend.services.goal_service import (
    calculate_goal_progress,
    refresh_goal_progress,
)
from backend.api.routes.tasks import get_tasks
from backend.api.routes.chat import delete_conversation
from backend.services.weekly_review_service import build_weekly_review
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


def test_daily_capacity_counts_approval_dictionary_items():
    engine, db, plan = _daily_plan_test_session()
    plan.available_minutes = 60
    try:
        approval_items = [
            {
                "task_id": None,
                "title": "Short Rest Break",
                "start_time": "2026-12-12T09:50:00",
                "end_time": "2026-12-12T10:00:00",
            },
            {
                "task_id": 7,
                "title": "Focused work",
                "start_time": "2026-12-12T09:00:00",
                "end_time": "2026-12-12T10:00:00",
            },
        ]

        assert work_minutes(approval_items) == 60
        validate_capacity(db, plan, approval_items)

        approval_items[1]["end_time"] = "2026-12-12T10:01:00"
        try:
            validate_capacity(db, plan, approval_items)
        except HTTPException as error:
            assert error.status_code == 400
        else:
            raise AssertionError("Expected approval dictionary capacity failure")
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_goal_progress_prefers_milestone_completion():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine)
    db = TestSession()

    try:
        goal = models.Goal(
            title="Progress test",
            status="active",
            progress=0,
        )
        db.add(goal)
        db.commit()
        db.refresh(goal)

        db.add_all([
            models.GoalMilestone(
                goal_id=goal.id,
                title="First",
                sequence=1,
                status="completed",
            ),
            models.GoalMilestone(
                goal_id=goal.id,
                title="Second",
                sequence=2,
                status="pending",
            ),
        ])
        db.commit()

        assert calculate_goal_progress(db, goal) == 50
        assert refresh_goal_progress(db, goal) == 50
        assert goal.progress == 50
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_task_search_and_sort():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine)
    db = TestSession()

    try:
        db.add_all([
            models.Task(title="Python practice", description="Learn functions", priority=2),
            models.Task(title="Read design notes", description="Review architecture", priority=5),
        ])
        db.commit()

        results = get_tasks(
            status=None,
            goal_id=None,
            milestone_id=None,
            scheduled_date=None,
            due_date=None,
            search="Python",
            sort="priority_desc",
            db=db,
        )
        assert len(results) == 1
        assert results[0].title == "Python practice"

        sorted_results = get_tasks(
            status=None,
            goal_id=None,
            milestone_id=None,
            scheduled_date=None,
            due_date=None,
            search=None,
            sort="priority_desc",
            db=db,
        )
        assert sorted_results[0].priority == 5
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_conversation_delete_removes_messages():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine)
    db = TestSession()

    try:
        conversation = models.Conversation(title="Delete me")
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        db.add(models.ChatMessage(
            conversation_id=conversation.id,
            role="user",
            content="Temporary message",
        ))
        db.commit()

        result = delete_conversation(conversation.id, db)
        assert result["conversation_id"] == conversation.id
        assert db.query(models.Conversation).count() == 0
        assert db.query(models.ChatMessage).count() == 0
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_weekly_review_uses_real_records():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine)
    db = TestSession()

    try:
        plan = models.DailyPlan(
            plan_date=date.today(),
            available_minutes=60,
            day_start="08:00",
            day_end="18:00",
            status="draft",
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)

        task = models.Task(
            title="Completed test task",
            status="completed",
            priority=3,
            due_date=date.today(),
            completed_at=datetime.now(),
        )
        db.add(task)
        db.commit()

        db.add(models.DailyPlanItem(
            daily_plan_id=plan.id,
            title="Completed activity",
            start_time=datetime.now(),
            end_time=datetime.now() + timedelta(minutes=30),
            status="completed",
        ))
        db.commit()

        week_start = date.today() - timedelta(days=date.today().weekday())
        review = build_weekly_review(db, week_start)

        assert review["tasks_completed"] >= 1
        assert review["activities_completed"] >= 1
        assert review["activities_total"] >= 1
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
