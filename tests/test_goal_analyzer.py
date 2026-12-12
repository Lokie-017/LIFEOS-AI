
from types import SimpleNamespace

from backend.goal_intelligence.goal_analyzer import GoalAnalyzer


def test_goal_analyzer():
    analyzer = GoalAnalyzer()

    goal = SimpleNamespace(
        title="Become an AI Engineer",
        description="Build strong AI and machine learning skills.",
        category="career",
        priority=5,
        start_date=None,
        target_date=None,
    )

    profile = SimpleNamespace(
        name="User",
        education="B.Tech CSE final year",
        occupation="Student",
        interests="AI, ML and automation",
        bio="Interested in building practical AI projects.",
    )

    memories = [
        SimpleNamespace(
            category="skill",
            content="Knows Python and FastAPI",
        ),
        SimpleNamespace(
            category="learning_goal",
            content="Wants to learn LangGraph and AI agents",
        ),
    ]

    result = analyzer.analyze_goal(
        goal=goal,
        profile=profile,
        memories=memories,
    )

    assert isinstance(result, dict)
    assert result["goal_summary"]
    assert result["strategy"]
    assert 3 <= len(result["milestones"]) <= 8

    for milestone in result["milestones"]:
        assert milestone["title"]
        assert milestone["description"]
        assert milestone["sequence"] >= 1
        assert milestone["suggested_days_from_start"] >= 1

    print("\nGOAL ANALYSIS: SUCCESS")
    print("\nGOAL SUMMARY:")
    print(result["goal_summary"])

    print("\nSTRATEGY:")
    print(result["strategy"])

    print("\nGENERATED MILESTONES:")

    for milestone in result["milestones"]:
        print(
            f'{milestone["sequence"]}. {milestone["title"]} '
            f'({milestone["suggested_days_from_start"]} days)'
        )
        print(milestone["description"])
        print()


if __name__ == "__main__":
    test_goal_analyzer()
