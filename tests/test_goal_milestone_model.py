
from backend.database import create_database, SessionLocal
from backend.models import Goal, GoalMilestone


def test_goal_milestone_relationship():

    create_database()

    db = SessionLocal()

    try:
        # Create a temporary goal.
        goal = Goal(
            title="Temporary Milestone Test",
            description="Testing the relationship",
            category="testing",
            priority=3,
            status="active",
            progress=0
        )

        db.add(goal)
        db.commit()
        db.refresh(goal)

        # Create two milestones for this goal.
        milestone1 = GoalMilestone(
            goal_id=goal.id,
            title="Learn Python",
            description="Complete Python fundamentals",
            sequence=1,
            status="pending"
        )

        milestone2 = GoalMilestone(
            goal_id=goal.id,
            title="Learn Machine Learning",
            description="Complete ML fundamentals",
            sequence=2,
            status="pending"
        )

        db.add_all([milestone1, milestone2])
        db.commit()

        # Verify relationship.
        db.refresh(goal)

        assert len(goal.milestones) == 2
        assert goal.milestones[0].title == "Learn Python"
        assert goal.milestones[1].title == "Learn Machine Learning"

        print("GOAL MILESTONE RELATIONSHIP: PASSED")

        # Test ORM cascade deletion.
        db.delete(goal)
        db.commit()

        remaining = (
            db.query(GoalMilestone)
            .filter(
                GoalMilestone.goal_id == goal.id
            )
            .count()
        )

        assert remaining == 0

        print("CASCADE DELETE: PASSED")

    finally:
        db.close()


if __name__ == "__main__":
    test_goal_milestone_relationship()
