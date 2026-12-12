
import streamlit as st
import requests

from frontend.utils.api import (
    get_all_memories,
    update_memory,
    delete_memory
)


st.title("🧠 Your Personal Memory")

st.caption(
    "Review and manage the information LIFEOS has saved about you."
)

st.divider()


CATEGORY_LABELS = {
    "personal_fact": "Personal fact",
    "career_goal": "Career goal",
    "learning_goal": "Learning goal",
    "project_goal": "Project goal",
    "preference": "Preference",
    "skill": "Skill",
    "commitment": "Commitment",
    "constraint": "Constraint",
    "experience": "Experience",
    "other": "Other"
}


# ----------------------------------
# SESSION STATE
# ----------------------------------

if "memory_edit_id" not in st.session_state:
    st.session_state.memory_edit_id = None

if "memory_delete_id" not in st.session_state:
    st.session_state.memory_delete_id = None


# ----------------------------------
# LOAD MEMORIES
# ----------------------------------

try:

    memories = get_all_memories()

    if not isinstance(memories, list):

        st.error(
            "The memories API returned an unexpected response."
        )

        st.stop()


    # ----------------------------------
    # DASHBOARD METRICS
    # ----------------------------------

    total_memories = len(memories)

    category_count = len({
        memory.get("category", "other")
        for memory in memories
    })

    high_importance = sum(
        1 for memory in memories
        if int(memory.get("importance") or 0) >= 4
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Memories",
        total_memories
    )

    col2.metric(
        "Categories",
        category_count
    )

    col3.metric(
        "High Importance",
        high_importance
    )

    st.divider()


    # ----------------------------------
    # SEARCH AND FILTER
    # ----------------------------------

    col1, col2 = st.columns([3, 1])

    with col1:

        search_text = st.text_input(
            "🔍 Search memories",
            placeholder="Search goals, skills, preferences..."
        )

    with col2:

        if st.button(
            "🔄 Refresh",
            use_container_width=True
        ):
            st.rerun()


    categories = sorted({
        memory.get("category", "other")
        for memory in memories
    })

    selected_category = st.selectbox(
        "Filter by category",
        ["All"] + categories,
        format_func=lambda value: (
            "All categories"
            if value == "All"
            else CATEGORY_LABELS.get(
                value,
                value.replace("_", " ").title()
            )
        )
    )


    filtered_memories = memories

    if selected_category != "All":

        filtered_memories = [
            memory
            for memory in filtered_memories
            if memory.get("category") == selected_category
        ]


    if search_text.strip():

        search_lower = search_text.strip().lower()

        filtered_memories = [
            memory
            for memory in filtered_memories
            if (
                search_lower in str(
                    memory.get("content", "")
                ).lower()
                or search_lower in str(
                    memory.get("category", "")
                ).lower()
            )
        ]


    st.caption(
        f"Showing {len(filtered_memories)} "
        f"of {total_memories} memories"
    )


    # ----------------------------------
    # MEMORY CARDS
    # ----------------------------------

    if not filtered_memories:

        st.info(
            "No memories match this filter. "
            "Memories are added automatically from conversations."
        )


    for memory in filtered_memories:

        memory_id = memory.get("id")

        category = memory.get("category", "other")

        label = CATEGORY_LABELS.get(
            category,
            category.replace("_", " ").title()
        )

        importance = memory.get("importance", 3)

        confidence = memory.get("confidence", 0)

        with st.container(border=True):

            col1, col2 = st.columns([5, 1])

            with col1:

                st.markdown(
                    f"**{label}** · Memory #{memory_id}"
                )

            with col2:

                st.caption(
                    f"Importance: {importance}/5"
                )

            st.write(
                memory.get("content", "")
            )

            details = f"Confidence: {confidence}%"

            source_id = memory.get(
                "source_conversation_id"
            )

            if source_id:

                details += (
                    f" · Source conversation: #{source_id}"
                )

            st.caption(details)

            edit_col, delete_col, _ = st.columns([1, 1, 4])

            with edit_col:

                if st.button(
                    "✏️ Edit",
                    key=f"edit_{memory_id}"
                ):

                    st.session_state.memory_edit_id = memory_id

                    st.session_state.memory_delete_id = None

                    st.rerun()


            with delete_col:

                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{memory_id}"
                ):

                    st.session_state.memory_delete_id = memory_id

                    st.session_state.memory_edit_id = None

                    st.rerun()


    # ----------------------------------
    # EDIT MEMORY
    # ----------------------------------

    edit_id = st.session_state.memory_edit_id

    if edit_id is not None:

        selected_memory = next(
            (
                item for item in memories
                if item.get("id") == edit_id
            ),
            None
        )

        st.divider()

        st.subheader(
            f"✏️ Edit Memory #{edit_id}"
        )

        if selected_memory is None:

            st.warning(
                "This memory no longer exists. Refresh the dashboard."
            )

            if st.button("Close editor"):

                st.session_state.memory_edit_id = None

                st.rerun()

        else:

            current_category = selected_memory.get(
                "category",
                "other"
            )

            valid_categories = list(
                CATEGORY_LABELS.keys()
            )

            with st.form(f"edit_memory_{edit_id}"):

                edited_content = st.text_area(
                    "Memory content",
                    value=selected_memory.get("content", ""),
                    height=120
                )

                edited_category = st.selectbox(
                    "Category",
                    valid_categories,
                    index=(
                        valid_categories.index(current_category)
                        if current_category in valid_categories
                        else valid_categories.index("other")
                    ),
                    format_func=lambda value: CATEGORY_LABELS[value]
                )

                edited_importance = st.slider(
                    "Importance",
                    min_value=1,
                    max_value=5,
                    value=max(
                        1,
                        min(
                            5,
                            int(selected_memory.get("importance") or 3)
                        )
                    )
                )

                edited_confidence = st.slider(
                    "Confidence",
                    min_value=0,
                    max_value=100,
                    value=max(
                        0,
                        min(
                            100,
                            int(selected_memory.get("confidence") or 0)
                        )
                    )
                )

                save_col, cancel_col = st.columns(2)

                with save_col:

                    save_changes = st.form_submit_button(
                        "💾 Save changes",
                        use_container_width=True
                    )

                with cancel_col:

                    cancel_edit = st.form_submit_button(
                        "Cancel",
                        use_container_width=True
                    )


                if save_changes:

                    if not edited_content.strip():

                        st.error(
                            "Memory content cannot be empty."
                        )

                    else:

                        try:

                            update_memory(
                                edit_id,
                                {
                                    "content": edited_content.strip(),
                                    "category": edited_category,
                                    "importance": edited_importance,
                                    "confidence": edited_confidence
                                }
                            )

                            st.session_state.memory_edit_id = None

                            st.success(
                                "Memory updated successfully."
                            )

                            st.rerun()

                        except requests.RequestException as error:

                            st.error(
                                f"Could not update memory: {error}"
                            )


                if cancel_edit:

                    st.session_state.memory_edit_id = None

                    st.rerun()


    # ----------------------------------
    # DELETE MEMORY
    # ----------------------------------

    delete_id = st.session_state.memory_delete_id

    if delete_id is not None:

        selected_memory = next(
            (
                item for item in memories
                if item.get("id") == delete_id
            ),
            None
        )

        st.divider()

        st.subheader(
            f"🗑️ Delete Memory #{delete_id}"
        )

        if selected_memory is None:

            st.warning(
                "This memory no longer exists."
            )

            if st.button("Close delete panel"):

                st.session_state.memory_delete_id = None

                st.rerun()

        else:

            st.warning(
                "Are you sure you want to permanently delete this memory?"
            )

            st.markdown(
                f"**{selected_memory.get('content', '')}**"
            )

            confirm_col, cancel_col = st.columns(2)

            with confirm_col:

                if st.button(
                    "Yes, delete memory",
                    type="primary",
                    use_container_width=True
                ):

                    try:

                        delete_memory(delete_id)

                        st.session_state.memory_delete_id = None

                        st.success(
                            "Memory deleted successfully."
                        )

                        st.rerun()

                    except requests.RequestException as error:

                        st.error(
                            f"Could not delete memory: {error}"
                        )


            with cancel_col:

                if st.button(
                    "Cancel deletion",
                    use_container_width=True
                ):

                    st.session_state.memory_delete_id = None

                    st.rerun()


except requests.HTTPError as error:

    st.error(
        f"Memory API error: {error}"
    )

    if error.response is not None:
        st.code(error.response.text)


except requests.RequestException as error:

    st.error(
        f"Could not connect to LIFEOS backend: {error}"
    )
