
from backend.database import create_database, SessionLocal
from backend.models import Goal, GoalMilestone, Task


def test_task_model():
    create_database()

    db = SessionLocal()

    try:
        # Create a test goal
        goal = Goal(
            title="Task Model Test Goal",
            description="Testing task relationships",
            category="career",
            priority=5,
            status="active",
            progress=0,
        )

        db.add(goal)
        db.commit()
        db.refresh(goal)

        # Create a test milestone
        milestone = GoalMilestone(
            goal_id=goal.id,
            title="Learn Python",
            description="Complete Python fundamentals",
            sequence=1,
            status="pending",
        )

        db.add(milestone)
        db.commit()
        db.refresh(milestone)

        # Create a task linked to the milestone
        task = Task(
            title="Practise Python functions",
            description="Solve 10 Python function problems",
            category="learning",
            priority=4,
            status="pending",
            goal_id=goal.id,
            milestone_id=milestone.id,
            estimated_minutes=60,
            actual_minutes=0,
        )

        db.add(task)
        db.commit()
        db.refresh(task)

        # Verify task
        assert task.id is not None
        assert task.title == "Practise Python functions"
        assert task.goal_id == goal.id
        assert task.milestone_id == milestone.id
        assert task.priority == 4
        assert task.estimated_minutes == 60

        print("TASK CREATION: PASSED")
        print("GOAL LINKING: PASSED")
        print("MILESTONE LINKING: PASSED")
        print("TIME TRACKING: PASSED")

        # Test standalone task
        standalone_task = Task(
            title="Read a book",
            description="Read 10 pages",
            category="personal",
            priority=2,
            status="pending",
        )

        db.add(standalone_task)
        db.commit()
        db.refresh(standalone_task)

        assert standalone_task.goal_id is None
        assert standalone_task.milestone_id is None

        print("STANDALONE TASK: PASSED")

        # Clean up test records
        db.delete(standalone_task)
        db.delete(task)
        db.delete(milestone)
        db.delete(goal)
        db.commit()

        print("\nALL TASK MODEL TESTS PASSED!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    test_task_model()
