
import streamlit as st
from datetime import date

from frontend.utils.api import (
    get_all_goals,
    get_all_tasks,
    get_daily_plans,
    get_daily_plan,
    get_weekly_review,
    get_decision_support,
)

st.set_page_config(
    page_title="LIFEOS AI",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 LIFEOS AI")
st.subheader("Your Personal AI Life Tutor")
st.write(
    "Think better. Plan smarter. Grow continuously."
)

st.divider()

today = date.today()
st.caption(today.strftime("%A, %B %d, %Y"))

try:
    goals_response = get_all_goals()
    goals = (
        goals_response.get("goals", [])
        if isinstance(goals_response, dict)
        else goals_response
    )
    tasks = get_all_tasks()
    plans = get_daily_plans(plan_date=today.isoformat())

    active_goals = [goal for goal in goals if goal["status"] == "active"]
    pending_tasks = [
        task for task in tasks
        if task["status"] in {"pending", "in_progress"}
    ]
    completed_tasks = [
        task for task in tasks
        if task["status"] == "completed"
    ]
    today_iso = today.isoformat()
    overdue_tasks = [
        task for task in pending_tasks
        if task.get("due_date")
        and task["due_date"] < today_iso
    ]
    due_today = [
        task for task in pending_tasks
        if task.get("due_date") == today_iso
        or task.get("scheduled_date") == today_iso
    ]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Active goals", len(active_goals))
    col2.metric("Pending tasks", len(pending_tasks))
    col3.metric("Completed tasks", len(completed_tasks))
    col4.metric("Today's plan", len(plans))
    st.caption(f"{len(overdue_tasks)} overdue tasks")

    st.subheader("What matters today")

    if due_today:
        for task in due_today[:8]:
            st.write(f"- **{task['title']}** ({task['status']})")
    elif plans:
        st.write("You have a plan for today. Review it in Daily Planner.")
    else:
        st.info("No tasks are due today. Open Daily Planner or create a task.")

    if active_goals:
        st.subheader("Active goals")
        for goal in active_goals[:5]:
            progress = int(goal.get("progress", 0))
            st.write(f"**{goal['title']}**")
            st.progress(min(max(progress, 0), 100) / 100)

    if plans:
        plan = get_daily_plan(plans[0]["id"])
        items = plan.get("items", []) if isinstance(plan, dict) else []
        if items:
            st.subheader("Today's schedule")
            for item in sorted(items, key=lambda value: value["start_time"]):
                st.write(
                    f"- {item['start_time'][11:16]}–"
                    f"{item['end_time'][11:16]}  "
                    f"**{item['title']}** — {item['status']}"
                )

except Exception as error:
    st.error(
        "LIFEOS could not load dashboard data. "
        "Confirm that the FastAPI backend is running."
    )
    st.caption(type(error).__name__)

st.divider()
with st.expander("Weekly review"):
    try:
        review = get_weekly_review(today.isoformat())
        week_col1, week_col2, week_col3, week_col4 = st.columns(4)
        week_col1.metric("Tasks completed", review["tasks_completed"])
        week_col2.metric("Overdue tasks", review["tasks_overdue"])
        week_col3.metric("Milestones completed", review["milestones_completed"])
        week_col4.metric(
            "Activities",
            f"{review['activities_completed']}/{review['activities_total']}",
        )
        if review["obstacles"]:
            for obstacle in review["obstacles"]:
                st.write(f"- {obstacle}")
    except Exception:
        st.info("Weekly review will appear when data is available.")

with st.expander("Decision support"):
    decision = st.text_area(
        "Describe a decision",
        key="dashboard_decision",
        placeholder="Example: Should I take on this new project?",
    )
    context = st.text_input(
        "Optional context",
        key="dashboard_decision_context",
    )
    if st.button("Analyze with LIFEOS"):
        if not decision.strip():
            st.warning("Describe the decision first.")
        else:
            try:
                with st.spinner("LIFEOS is comparing options..."):
                    result = get_decision_support(decision, context)
                st.write(result["analysis"])
            except Exception as error:
                st.error(f"Decision support is unavailable: {error}")

st.markdown(
    "Use the sidebar to open **AI Tutor**, **Goals**, "
    "**Tasks**, **Daily Planner**, or **Profile & Memory**."
)

st.divider()

st.caption(
    "LIFEOS AI | Build your better self."
)
