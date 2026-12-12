
import requests
import streamlit as st

from frontend.utils.api import (
    get_all_goals,
    analyze_goal,
    get_goal_milestones,
    approve_goal_milestones,
    update_goal_milestone,
    delete_goal_milestone,
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.title("🎯 Goal Intelligence")

st.caption(
    "Turn your ambitions into practical, achievable milestones."
)

st.divider()


# =========================================================
# SESSION STATE
# =========================================================

if "goal_analysis" not in st.session_state:
    st.session_state.goal_analysis = None

if "analyzed_goal_id" not in st.session_state:
    st.session_state.analyzed_goal_id = None

if "edited_milestones" not in st.session_state:
    st.session_state.edited_milestones = []


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def show_api_error(error):
    """Display useful backend error details."""

    if isinstance(error, requests.HTTPError):
        response = error.response

        if response is not None:
            try:
                detail = response.json().get(
                    "detail",
                    response.text
                )
            except ValueError:
                detail = response.text

            st.error(f"API Error: {detail}")
            return

    st.error(f"Something went wrong: {error}")


def extract_list_response(data, key):
    """
    Normalize API responses into a list.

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


def load_saved_milestones(goal_id):
    """Load milestones belonging to a particular goal."""

    response = get_goal_milestones(goal_id)

    return extract_list_response(
        response,
        "milestones"
    )


# =========================================================
# LOAD EXISTING GOALS
# =========================================================

st.subheader("🎯 Select Your Goal")

try:
    goals_response = get_all_goals(status="active")

    # IMPORTANT FIX:
    # The API returns {"total": 2, "goals": [...]}
    # Extract the actual list before iterating.

    goals = extract_list_response(
        goals_response,
        "goals"
    )

except requests.RequestException as error:
    show_api_error(error)
    st.stop()

except Exception as error:
    st.error(f"Could not load goals: {error}")
    st.stop()


# Validate the returned goal objects.

goals = [
    goal
    for goal in goals
    if isinstance(goal, dict)
    and "id" in goal
    and "title" in goal
]

if not goals:
    st.info(
        "You don't have any active goals yet. "
        "Create a goal from your Goal Management section first."
    )
    st.stop()


# =========================================================
# GOAL SELECTION
# =========================================================

goal_options = {
    f'{goal["title"]} (ID: {goal["id"]})': goal
    for goal in goals
}

selected_label = st.selectbox(
    "Choose a goal to analyze",
    options=list(goal_options.keys()),
)

selected_goal = goal_options[selected_label]

goal_id = selected_goal["id"]


# =========================================================
# CLEAR STALE ANALYSIS WHEN GOAL CHANGES
# =========================================================

if st.session_state.analyzed_goal_id != goal_id:

    st.session_state.goal_analysis = None

    st.session_state.edited_milestones = []

    st.session_state.analyzed_goal_id = goal_id


# =========================================================
# SELECTED GOAL DETAILS
# =========================================================

st.divider()

st.subheader("📌 Your Selected Goal")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Priority",
    f'{selected_goal.get("priority", 3)}/5'
)

col2.metric(
    "Progress",
    f'{selected_goal.get("progress", 0)}%'
)

col3.metric(
    "Category",
    selected_goal.get("category", "personal").title()
)

st.write(f'**Goal:** {selected_goal["title"]}')

description = selected_goal.get("description")

if description:
    st.write(description)

if selected_goal.get("start_date"):
    st.caption(
        f'Start date: {selected_goal["start_date"]}'
    )

if selected_goal.get("target_date"):
    st.caption(
        f'Target date: {selected_goal["target_date"]}'
    )

st.divider()


# =========================================================
# EXISTING MILESTONES
# =========================================================

st.subheader("📋 Saved Milestones")

try:

    saved_milestones = load_saved_milestones(goal_id)

    if saved_milestones:

        for milestone in saved_milestones:

            if not isinstance(milestone, dict):
                continue

            milestone_id = milestone.get("id")

            sequence = milestone.get("sequence", 0)

            title = milestone.get(
                "title",
                "Untitled milestone"
            )

            status = milestone.get(
                "status",
                "pending"
            )

            with st.expander(
                f"{sequence}. {title} — {status.title()}"
            ):

                st.write(
                    milestone.get("description", "")
                )

                if milestone.get("target_date"):

                    st.caption(
                        f'Target date: {milestone["target_date"]}'
                    )

                if milestone.get("completed_at"):

                    st.caption(
                        f'Completed at: {milestone["completed_at"]}'
                    )

                # -----------------------------------------
                # UPDATE MILESTONE STATUS
                # -----------------------------------------

                status_options = [
                    "pending",
                    "in_progress",
                    "completed",
                    "skipped",
                ]

                current_status = status

                with st.form(
                    f"update_milestone_{milestone_id}"
                ):

                    new_status = st.selectbox(
                        "Milestone status",
                        status_options,
                        index=(
                            status_options.index(current_status)
                            if current_status in status_options
                            else 0
                        ),
                    )

                    update_clicked = st.form_submit_button(
                        "Update milestone"
                    )

                    if update_clicked:

                        try:

                            update_goal_milestone(
                                goal_id,
                                milestone_id,
                                {"status": new_status},
                            )

                            st.success(
                                "Milestone updated successfully."
                            )

                            st.rerun()

                        except requests.RequestException as error:

                            show_api_error(error)

                # -----------------------------------------
                # DELETE MILESTONE
                # -----------------------------------------

                if st.button(
                    "🗑️ Delete milestone",
                    key=f"delete_{milestone_id}",
                    type="secondary",
                ):

                    try:

                        delete_goal_milestone(
                            goal_id,
                            milestone_id,
                        )

                        st.success(
                            "Milestone deleted successfully."
                        )

                        st.rerun()

                    except requests.RequestException as error:

                        show_api_error(error)

    else:

        st.info(
            "No milestones saved for this goal yet."
        )

except requests.RequestException as error:

    show_api_error(error)

    saved_milestones = []

except Exception as error:

    st.error(
        f"Could not load saved milestones: {error}"
    )

    saved_milestones = []


st.divider()


# =========================================================
# GENERATE AI ROADMAP
# =========================================================

st.subheader("🤖 Generate an AI Roadmap")

if saved_milestones:

    st.warning(
        "This goal already has saved milestones. "
        "The backend prevents approving another roadmap until "
        "you manage or delete the existing milestones."
    )


if st.button(
    "✨ Analyze My Goal with LIFEOS",
    use_container_width=True,
    disabled=bool(saved_milestones),
):

    try:

        with st.spinner(
            "LIFEOS is understanding your goal "
            "and creating a roadmap..."
        ):

            result = analyze_goal(goal_id)

        if not isinstance(result, dict):
            raise ValueError(
                "Invalid response received from goal analysis API."
            )

        analysis = result.get("analysis")

        if not isinstance(analysis, dict):
            raise ValueError(
                "The API response does not contain valid analysis."
            )

        milestones = analysis.get("milestones", [])

        if not isinstance(milestones, list):
            raise ValueError(
                "AI analysis returned an invalid milestones list."
            )

        st.session_state.goal_analysis = analysis

        st.session_state.edited_milestones = [
            {
                "title": item.get("title", ""),
                "description": item.get("description", ""),
                "sequence": item.get("sequence", index + 1),
                "suggested_days_from_start": item.get(
                    "suggested_days_from_start",
                    1
                ),
            }
            for index, item in enumerate(milestones)
            if isinstance(item, dict)
        ]

        st.success(
            "Your personalized roadmap is ready!"
        )

        st.rerun()

    except requests.RequestException as error:

        show_api_error(error)

    except Exception as error:

        st.error(
            f"Could not generate roadmap: {error}"
        )


# =========================================================
# DISPLAY AND EDIT AI ROADMAP
# =========================================================

analysis = st.session_state.goal_analysis

if analysis:

    st.divider()

    st.subheader("🧠 AI Goal Analysis")

    # ---------------------------------------------
    # GOAL SUMMARY
    # ---------------------------------------------

    st.markdown("**Goal Summary**")

    st.write(
        analysis.get(
            "goal_summary",
            "No goal summary available."
        )
    )

    # ---------------------------------------------
    # RECOMMENDED STRATEGY
    # ---------------------------------------------

    st.markdown("**Recommended Strategy**")

    st.write(
        analysis.get(
            "strategy",
            "No strategy available."
        )
    )

    st.divider()

    # ---------------------------------------------
    # EDIT MILESTONES
    # ---------------------------------------------

    st.subheader(
        "🛠️ Review and Edit Your Milestones"
    )

    st.info(
        "You can edit the suggested milestone details and "
        "timelines before approving. Nothing is saved "
        "until you approve."
    )

    edited_items = []

    for index, item in enumerate(
        st.session_state.edited_milestones
    ):

        with st.container(border=True):

            st.markdown(
                f"### Milestone {index + 1}"
            )

            title = st.text_input(
                "Milestone title",
                value=item["title"],
                key=f"milestone_title_{goal_id}_{index}",
            )

            description = st.text_area(
                "Description",
                value=item["description"],
                key=f"milestone_description_{goal_id}_{index}",
            )

            days = st.number_input(
                "Suggested days from goal start",
                min_value=1,
                max_value=3650,
                value=max(
                    1,
                    int(item["suggested_days_from_start"])
                ),
                step=1,
                key=f"milestone_days_{goal_id}_{index}",
            )

            edited_items.append(
                {
                    "title": title.strip(),
                    "description": description.strip(),
                    "sequence": index + 1,
                    "suggested_days_from_start": int(days),
                }
            )

    st.divider()

    # =====================================================
    # APPROVE AND SAVE ROADMAP
    # =====================================================

    if st.button(
        "✅ Approve and Save Roadmap",
        type="primary",
        use_container_width=True,
    ):

        valid_items = (
            bool(edited_items)
            and all(
                item["title"] and item["description"]
                for item in edited_items
            )
        )

        if not valid_items:

            st.error(
                "Add at least one milestone. "
                "Every milestone must have a title and description."
            )

        else:

            try:

                with st.spinner(
                    "Saving your approved roadmap..."
                ):

                    result = approve_goal_milestones(
                        goal_id,
                        edited_items,
                    )

                saved_count = (
                    result.get("saved_count", len(edited_items))
                    if isinstance(result, dict)
                    else len(edited_items)
                )

                st.session_state.goal_analysis = None

                st.session_state.edited_milestones = []

                st.success(
                    f"Success! {saved_count} milestones "
                    "have been saved to your LIFEOS account."
                )

                st.rerun()

            except requests.RequestException as error:

                show_api_error(error)

            except Exception as error:

                st.error(
                    f"Could not save roadmap: {error}"
                )


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    "LIFEOS AI • Goal Intelligence • "
    "Plan with purpose. Execute with discipline."
)
