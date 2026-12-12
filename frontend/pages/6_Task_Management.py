
import streamlit as st
from datetime import date

from frontend.utils.api import (
    get_all_tasks,
    create_task,
    update_task,
    delete_task,
    get_all_goals,
    get_goal_milestones,
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="LIFEOS | Task Management",
    page_icon="📋",
    layout="wide",
)


# ==========================================
# HELPERS
# ==========================================

def show_error(error):
    st.error(f"Something went wrong: {error}")


def normalize_list_response(data, key):
    """
    Convert API responses into a consistent list.

    Supports:
        [{"id": 1}, {"id": 2}]

    And:
        {
            "total": 2,
            "goals": [{"id": 1}, {"id": 2}]
        }
    """

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        result = data.get(key, [])

        if isinstance(result, list):
            return result

    return []


def load_tasks(status=None, search=None, sort="created_desc"):
    try:
        response = get_all_tasks(
            status=status,
            search=search,
            sort=sort,
        )
        return normalize_list_response(response, "tasks")

    except Exception as error:
        show_error(error)
        return []


def load_goals():
    try:
        response = get_all_goals(status="active")

        goals = normalize_list_response(
            response,
            "goals"
        )

        return [
            goal for goal in goals
            if isinstance(goal, dict)
            and "id" in goal
            and "title" in goal
        ]

    except Exception as error:
        show_error(error)
        return []


def load_milestones(goal_id):
    try:
        response = get_goal_milestones(goal_id)

        return normalize_list_response(
            response,
            "milestones"
        )

    except Exception as error:
        show_error(error)
        return []


# ==========================================
# PAGE HEADER
# ==========================================

st.title("📋 Task Management")

st.caption(
    "Turn your goals into actionable tasks. "
    "Track priorities, deadlines and completion."
)

st.divider()


# ==========================================
# TASK OVERVIEW
# ==========================================

all_tasks = load_tasks()

total_tasks = len(all_tasks)

pending_tasks = sum(
    1 for task in all_tasks
    if task.get("status") == "pending"
)

progress_tasks = sum(
    1 for task in all_tasks
    if task.get("status") == "in_progress"
)

completed_tasks = sum(
    1 for task in all_tasks
    if task.get("status") == "completed"
)

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Tasks", total_tasks)
col2.metric("Pending", pending_tasks)
col3.metric("In Progress", progress_tasks)
col4.metric("Completed", completed_tasks)

st.divider()


# ==========================================
# CREATE TASK
# ==========================================

st.subheader("➕ Create a New Task")

goals = load_goals()

# FIX: goals is now always a list.
goal_options = [None] + goals

selected_goal = st.selectbox(
    "Link to a Goal (Optional)",
    options=goal_options,
    format_func=lambda goal: (
        "No goal selected"
        if goal is None
        else goal["title"]
    ),
    key="task_goal_selector",
)

selected_goal_id = (
    selected_goal["id"]
    if selected_goal is not None
    else None
)


# ==========================================
# MILESTONE SELECTION
# ==========================================

milestones = []

if selected_goal_id is not None:
    milestones = load_milestones(selected_goal_id)

milestone_options = [None] + milestones

selected_milestone = st.selectbox(
    "Link to a Milestone (Optional)",
    options=milestone_options,
    format_func=lambda milestone: (
        "No milestone selected"
        if milestone is None
        else (
            f'{milestone.get("sequence", 0)}. '
            f'{milestone.get("title", "Untitled milestone")}'
        )
    ),
    key=f"task_milestone_{selected_goal_id}",
)

selected_milestone_id = (
    selected_milestone["id"]
    if selected_milestone is not None
    else None
)


# ==========================================
# TASK CREATION FORM
# ==========================================

with st.form("create_task_form"):

    task_title = st.text_input(
        "Task Title",
        placeholder="Example: Practise Python functions",
    )

    task_description = st.text_area(
        "Description",
        placeholder="Describe what needs to be done...",
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        category = st.selectbox(
            "Category",
            [
                "personal",
                "career",
                "learning",
                "project",
                "health",
                "other",
            ],
        )

    with col2:
        priority = st.select_slider(
            "Priority",
            options=[1, 2, 3, 4, 5],
            value=3,
            format_func=lambda value: {
                1: "Very Low",
                2: "Low",
                3: "Medium",
                4: "High",
                5: "Critical",
            }[value],
        )

    with col3:
        estimated_minutes = st.number_input(
            "Estimated Time (minutes)",
            min_value=1,
            max_value=1440,
            value=30,
        )

    col1, col2 = st.columns(2)

    with col1:
        set_schedule = st.checkbox("Set scheduled date")

        scheduled_date = (
            st.date_input(
                "Scheduled Date",
                value=date.today(),
            )
            if set_schedule
            else None
        )

    with col2:
        set_due_date = st.checkbox("Set due date")

        due_date = (
            st.date_input(
                "Due Date",
                value=date.today(),
            )
            if set_due_date
            else None
        )

    submitted = st.form_submit_button(
        "Create Task",
        use_container_width=True,
    )

    if submitted:

        if not task_title.strip():

            st.warning("Please enter a task title.")

        elif (
            scheduled_date
            and due_date
            and scheduled_date > due_date
        ):

            st.warning(
                "Scheduled date cannot be after the due date."
            )

        else:

            payload = {
                "title": task_title.strip(),
                "description": task_description,
                "category": category,
                "priority": priority,
                "status": "pending",
                "goal_id": selected_goal_id,
                "milestone_id": selected_milestone_id,
                "estimated_minutes": int(estimated_minutes),
                "actual_minutes": 0,
            }

            if scheduled_date:
                payload["scheduled_date"] = str(scheduled_date)

            if due_date:
                payload["due_date"] = str(due_date)

            try:

                create_task(payload)

                st.success("Task created successfully!")

                st.rerun()

            except Exception as error:

                show_error(error)


st.divider()


# ==========================================
# VIEW AND FILTER TASKS
# ==========================================

st.subheader("📝 Your Tasks")

filter_col, search_col, sort_col = st.columns([1, 2, 1])
with filter_col:
    filter_status = st.selectbox(
        "Filter by Status",
        [
            "all",
            "pending",
            "in_progress",
            "completed",
            "cancelled",
        ],
    )
with search_col:
    search_text = st.text_input(
        "Search tasks",
        placeholder="Title or description",
    )
with sort_col:
    sort_option = st.selectbox(
        "Sort",
        [
            "created_desc",
            "created_asc",
            "due_asc",
            "due_desc",
            "priority_desc",
            "priority_asc",
        ],
        format_func=lambda value: {
            "created_desc": "Newest",
            "created_asc": "Oldest",
            "due_asc": "Due soon",
            "due_desc": "Due later",
            "priority_desc": "Priority high",
            "priority_asc": "Priority low",
        }[value],
    )

tasks = load_tasks(
    status=None if filter_status == "all" else filter_status,
    search=search_text.strip() or None,
    sort=sort_option,
)

# Ignore malformed records.
tasks = [
    task for task in tasks
    if isinstance(task, dict)
    and "id" in task
    and "title" in task
]


# ==========================================
# DISPLAY TASKS
# ==========================================

if not tasks:

    st.info(
        "No tasks found. Create your first task above."
    )

else:

    for task in tasks:

        task_status = task.get("status", "pending")

        status_icon = {
            "pending": "🟡",
            "in_progress": "🔵",
            "completed": "🟢",
            "cancelled": "⚫",
        }.get(task_status, "📌")

        with st.container(border=True):

            col1, col2 = st.columns([4, 1])

            with col1:

                st.markdown(
                    f"### {status_icon} {task['title']}"
                )

                st.caption(
                    f"Category: {task.get('category', 'other')} | "
                    f"Priority: {task.get('priority', 3)}/5"
                )

            with col2:

                st.write(
                    f"**{task_status.replace('_', ' ').title()}**"
                )

            if task.get("description"):
                st.write(task["description"])

            detail_col1, detail_col2, detail_col3 = st.columns(3)

            detail_col1.write(
                f"**Estimated:** "
                f"{task.get('estimated_minutes') or '-'} min"
            )

            detail_col2.write(
                f"**Actual:** "
                f"{task.get('actual_minutes', 0)} min"
            )

            detail_col3.write(
                f"**Due:** "
                f"{task.get('due_date') or 'Not set'}"
            )

            # ======================================
            # MANAGE TASK
            # ======================================

            with st.expander("Manage this task"):

                status_options = [
                    "pending",
                    "in_progress",
                    "completed",
                    "cancelled",
                ]

                new_status = st.selectbox(
                    "Update Status",
                    status_options,
                    index=(
                        status_options.index(task_status)
                        if task_status in status_options
                        else 0
                    ),
                    key=f"status_{task['id']}",
                )

                new_actual_minutes = st.number_input(
                    "Actual Time Spent (minutes)",
                    min_value=0,
                    value=int(
                        task.get("actual_minutes") or 0
                    ),
                    key=f"actual_{task['id']}",
                )

                col1, col2 = st.columns(2)

                with col1:

                    if st.button(
                        "Update Task",
                        key=f"update_{task['id']}",
                        use_container_width=True,
                    ):

                        try:

                            update_task(
                                task["id"],
                                {
                                    "status": new_status,
                                    "actual_minutes": int(
                                        new_actual_minutes
                                    ),
                                },
                            )

                            st.success("Task updated!")

                            st.rerun()

                        except Exception as error:

                            show_error(error)

                with col2:

                    if st.button(
                        "Delete Task",
                        key=f"delete_{task['id']}",
                        use_container_width=True,
                        type="secondary",
                    ):

                        try:

                            delete_task(task["id"])

                            st.success("Task deleted!")

                            st.rerun()

                        except Exception as error:

                            show_error(error)


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "LIFEOS Task Management | "
    "Build consistency through small actions."
)
