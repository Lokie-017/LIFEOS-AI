import streamlit as st
from datetime import date, datetime, time

from frontend.utils.api import (
    create_daily_plan,
    get_daily_plans,
    get_daily_plan,
    generate_daily_schedule,
    approve_daily_schedule,
    update_daily_plan_item,
    delete_daily_plan_item,
    delete_daily_plan,
)


st.set_page_config(
    page_title="LIFEOS | Daily Planner",
    page_icon="🗓️",
    layout="wide",
)

st.title("🗓️ LIFEOS Daily Planner")
st.caption("Turn your goals and tasks into a realistic daily schedule.")

API_ERROR = "Could not communicate with the LIFEOS backend."


def show_error(error):
    """Display an API error in a user-friendly way."""
    if isinstance(error, dict):
        detail = error.get("detail", str(error))
    else:
        detail = str(error)

    st.error(detail or API_ERROR)


def get_response_data(response):
    """Support API helpers that return either dictionaries or response objects."""
    if hasattr(response, "json"):
        return response.json()
    return response


def call_api(function, *args, **kwargs):
    """Run an API helper and normalize its response."""
    try:
        response = function(*args, **kwargs)

        if hasattr(response, "raise_for_status"):
            response.raise_for_status()

        return get_response_data(response)

    except Exception as exc:
        show_error(exc)
        return None


def parse_ai_time(value):
    return datetime.fromisoformat(value).time()


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "daily_plan_suggestion" not in st.session_state:
    st.session_state.daily_plan_suggestion = None

if "daily_plan_suggestion_id" not in st.session_state:
    st.session_state.daily_plan_suggestion_id = None


# --------------------------------------------------
# SELECT DATE AND CREATE / LOAD PLAN
# --------------------------------------------------

st.subheader("1. Plan your day")

col1, col2, col3 = st.columns(3)

with col1:
    selected_date = st.date_input(
        "Planning date",
        value=date.today(),
        key="daily_planner_date",
    )

with col2:
    available_hours = st.number_input(
        "Available hours",
        min_value=1,
        max_value=16,
        value=6,
        step=1,
    )

with col3:
    available_minutes = int(available_hours * 60)
    st.metric("Available time", f"{available_minutes} minutes")


col4, col5 = st.columns(2)

with col4:
    day_start = st.time_input(
        "Day starts",
        value=time(6, 0),
    )

with col5:
    day_end = st.time_input(
        "Day ends",
        value=time(22, 0),
    )

notes = st.text_area(
    "Additional instructions (optional)",
    placeholder="Example: Keep the morning for focused learning. Include breaks.",
)

if day_end <= day_start:
    st.error("End time must be later than start time.")
    st.stop()

if available_minutes > (
    datetime.combine(selected_date, day_end)
    - datetime.combine(selected_date, day_start)
).total_seconds() / 60:
    st.warning(
        "Your available minutes exceed the selected working-hour window. "
        "Reduce available hours or extend your day."
    )


# Load an existing plan for this date.
plans_response = call_api(
    get_daily_plans,
    plan_date=selected_date,
)

if plans_response is None:
    st.stop()

if isinstance(plans_response, dict):
    plans = plans_response.get("items", [])
else:
    plans = plans_response if isinstance(plans_response, list) else []

existing_plan = next(
    (
        plan for plan in plans
        if str(plan.get("plan_date")) == selected_date.isoformat()
    ),
    None,
)

plan = None

if existing_plan:
    plan = call_api(get_daily_plan, existing_plan["id"])
    if plan is None:
        st.stop()

    st.info(
        f"Existing plan found for {selected_date}. "
        f"Status: **{plan.get('status', 'unknown')}**"
    )

else:
    if st.button("Create Daily Plan", type="primary"):
        plan_payload = {
            "plan_date": selected_date.isoformat(),
            "available_minutes": available_minutes,
            "day_start": day_start.strftime("%H:%M"),
            "day_end": day_end.strftime("%H:%M"),
            "notes": notes,
        }

        created = call_api(create_daily_plan, plan_payload)

        if created:
            st.success("Daily plan created successfully.")
            st.rerun()


# --------------------------------------------------
# GENERATE AI SCHEDULE
# --------------------------------------------------

if plan:
    plan_id = plan["id"]
    saved_items = plan.get("items", [])

    st.divider()
    st.subheader("2. Generate your AI schedule")

    if plan.get("status") == "completed":
        st.info("This daily plan is already completed.")
    elif saved_items:
        st.info(
            "This plan already has saved activities. "
            "You can manage them below."
        )
    else:
        if st.button("✨ Generate AI Daily Schedule", type="primary"):
            with st.spinner(
                "LIFEOS is analyzing your goals, tasks, milestones and memories..."
            ):
                result = call_api(generate_daily_schedule, plan_id)

            if result:
                st.session_state.daily_plan_suggestion = result.get(
                    "suggestion"
                )
                st.session_state.daily_plan_suggestion_id = plan_id
                st.success("AI schedule generated. Review it before approval.")
                st.rerun()


# --------------------------------------------------
# REVIEW AND EDIT AI SUGGESTIONS
# --------------------------------------------------

suggestion = st.session_state.daily_plan_suggestion

if (
    suggestion
    and st.session_state.daily_plan_suggestion_id == (
        plan["id"] if plan else None
    )
):
    st.divider()
    st.subheader("3. Review your AI-generated schedule")

    st.markdown("**Daily summary**")
    st.write(suggestion.get("daily_summary", ""))

    st.markdown("**AI planning strategy**")
    st.write(suggestion.get("strategy", ""))

    activities = suggestion.get("activities", [])

    st.metric(
        "Total scheduled time",
        f"{suggestion.get('total_scheduled_minutes', 0)} minutes",
    )

    st.caption("Edit each activity before saving your schedule.")

    edited_activities = []

    for index, activity in enumerate(activities):
        with st.expander(
            f"Activity {index + 1}: {activity.get('title', 'Untitled')}",
            expanded=True,
        ):
            title = st.text_input(
                "Activity title",
                value=activity.get("title", ""),
                key=f"daily_title_{plan['id']}_{index}",
            )

            description = st.text_area(
                "Description",
                value=activity.get("description", ""),
                key=f"daily_description_{plan['id']}_{index}",
            )

            reason = st.text_area(
                "Why LIFEOS recommended this",
                value=activity.get("ai_reason", ""),
                key=f"daily_reason_{plan['id']}_{index}",
            )

            start_value = parse_ai_time(activity["start_time"])
            end_value = parse_ai_time(activity["end_time"])

            time_col1, time_col2 = st.columns(2)

            with time_col1:
                start_time = st.time_input(
                    "Start time",
                    value=start_value,
                    key=f"daily_start_{plan['id']}_{index}",
                )

            with time_col2:
                end_time = st.time_input(
                    "End time",
                    value=end_value,
                    key=f"daily_end_{plan['id']}_{index}",
                )

            priority = st.slider(
                "Priority",
                min_value=1,
                max_value=5,
                value=int(activity.get("priority", 3)),
                key=f"daily_priority_{plan['id']}_{index}",
                help="1 = lowest priority, 5 = highest priority.",
            )

            edited_activities.append({
                "task_id": activity.get("task_id"),
                "title": title.strip(),
                "description": description,
                "start_time": datetime.combine(
                    selected_date, start_time
                ).isoformat(),
                "end_time": datetime.combine(
                    selected_date, end_time
                ).isoformat(),
                "priority": priority,
                "ai_reason": reason,
            })

    approve_col, discard_col = st.columns(2)

    with approve_col:
        if st.button(
            "✅ Approve and Save Schedule",
            type="primary",
            disabled=not edited_activities,
            use_container_width=True,
        ):
            invalid = False

            for item in edited_activities:
                if not item["title"]:
                    st.error("Every activity must have a title.")
                    invalid = True
                    break

                if item["end_time"] <= item["start_time"]:
                    st.error(
                        f"Invalid time range for '{item['title']}'."
                    )
                    invalid = True
                    break

            if not invalid:
                with st.spinner("Saving your approved schedule..."):
                    saved = call_api(
                        approve_daily_schedule,
                        plan["id"],
                        edited_activities,
                    )

                if saved:
                    st.session_state.daily_plan_suggestion = None
                    st.session_state.daily_plan_suggestion_id = None
                    st.success("Your daily schedule has been saved!")
                    st.rerun()

    with discard_col:
        if st.button(
            "Discard Suggestion",
            use_container_width=True,
        ):
            st.session_state.daily_plan_suggestion = None
            st.session_state.daily_plan_suggestion_id = None
            st.rerun()


# --------------------------------------------------
# DISPLAY AND MANAGE SAVED ACTIVITIES
# --------------------------------------------------

if plan and plan.get("items"):
    st.divider()
    st.subheader("4. Your saved daily schedule")

    refreshed_plan = call_api(get_daily_plan, plan["id"])

    if refreshed_plan:
        saved_items = refreshed_plan.get("items", [])

        for item in saved_items:
            start = datetime.fromisoformat(
                item["start_time"]
            ).strftime("%I:%M %p")

            end = datetime.fromisoformat(
                item["end_time"]
            ).strftime("%I:%M %p")

            with st.container(border=True):
                st.markdown(f"**{item['title']}**")
                st.caption(f"{start} – {end}")
                st.write(item.get("description", ""))

                current_status = item.get("status", "planned")

                status_options = [
                    "planned",
                    "in_progress",
                    "completed",
                    "skipped",
                ]

                status_col, action_col = st.columns([3, 1])

                with status_col:
                    new_status = st.selectbox(
                        "Activity status",
                        status_options,
                        index=status_options.index(current_status),
                        key=f"saved_status_{item['id']}",
                    )

                with action_col:
                    st.write("")
                    st.write("")
                    if st.button(
                        "Update",
                        key=f"update_item_{item['id']}",
                    ):
                        result = call_api(
                            update_daily_plan_item,
                            plan["id"],
                            item["id"],
                            {"status": new_status},
                        )

                        if result is not None:
                            st.success("Activity updated.")
                            st.rerun()

                if st.button(
                    "Delete activity",
                    key=f"delete_item_{item['id']}",
                ):
                    result = call_api(
                        delete_daily_plan_item,
                        plan["id"],
                        item["id"],
                    )

                    if result is not None:
                        st.success("Activity deleted.")
                        st.rerun()

        completed_count = sum(
            1 for item in saved_items
            if item.get("status") == "completed"
        )

        total_count = len(saved_items)

        st.progress(
            completed_count / total_count if total_count else 0
        )

        st.caption(
            f"{completed_count} of {total_count} activities completed."
        )

        if st.button("Delete Entire Daily Plan"):
            deleted = call_api(delete_daily_plan, plan["id"])

            if deleted is not None:
                st.session_state.daily_plan_suggestion = None
                st.session_state.daily_plan_suggestion_id = None
                st.success("Daily plan deleted.")
                st.rerun()