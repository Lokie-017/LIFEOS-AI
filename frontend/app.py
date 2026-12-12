
import streamlit as st
from datetime import date

from frontend.utils.api import (
    get_all_goals,
    get_all_tasks,
    get_daily_plans,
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
    goals = get_all_goals()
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

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Active goals", len(active_goals))
    col2.metric("Pending tasks", len(pending_tasks))
    col3.metric("Completed tasks", len(completed_tasks))
    col4.metric("Today's plan", len(plans))

    st.subheader("What matters today")

    today_tasks = [
        task for task in pending_tasks
        if task.get("scheduled_date") == today.isoformat()
        or task.get("due_date") == today.isoformat()
    ]

    if today_tasks:
        for task in today_tasks[:8]:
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

except Exception as error:
    st.error(
        "LIFEOS could not load dashboard data. "
        "Confirm that the FastAPI backend is running."
    )
    st.caption(type(error).__name__)

st.divider()
st.markdown(
    "Use the sidebar to open **AI Tutor**, **My Profile**, "
    "**Memory Dashboard**, **Goal Intelligence**, "
    "**Task Management**, or **Daily Planner**."
)

st.divider()

st.caption(
    "LIFEOS AI | Build your better self."
)
