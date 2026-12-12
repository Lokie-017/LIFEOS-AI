
import streamlit as st
import requests

from frontend.utils.api import (
    get_profile,
    update_profile,
    get_all_memories,
    update_memory,
    delete_memory,
)


st.title("👤 Profile & Memory")

st.write(
    "Help LIFEOS understand your background, "
    "ambitions and personal preferences."
)

profile_tab, memory_tab = st.tabs(["Profile", "Personal Memory"])


with profile_tab:
    try:
        profile = get_profile()

        with st.form("profile_form"):
            name = st.text_input(
                "Your name",
                value=profile.get("name") or ""
            )

            background = st.text_area(
                "Your background",
                value=profile.get("background") or "",
                help="Education, experience and current situation."
            )

            interests = st.text_area(
                "Your interests",
                value=profile.get("interests") or ""
            )

            goals = st.text_area(
                "Your goals",
                value=profile.get("goals") or ""
            )

            preferences = st.text_area(
                "Your preferences",
                value=profile.get("preferences") or ""
            )

            constraints = st.text_area(
                "Your constraints",
                value=profile.get("constraints") or "",
                help="Available time, budget and other limitations."
            )

            submitted = st.form_submit_button(
                "💾 Save My Profile",
                use_container_width=True
            )

            if submitted:
                data = {
                    "name": name,
                    "background": background,
                    "interests": interests,
                    "goals": goals,
                    "preferences": preferences,
                    "constraints": constraints
                }
                update_profile(data)
                st.success("Your personal profile was saved successfully!")
                st.rerun()

    except requests.HTTPError as error:
        st.error(f"Profile API error: {error}")
        if error.response is not None:
            st.code(error.response.text)
    except requests.RequestException as error:
        st.error(f"Could not connect to LIFEOS backend: {error}")


with memory_tab:
    st.caption("Review and maintain information LIFEOS has remembered.")
    try:
        memories = get_all_memories()
        if not memories:
            st.info("No memories saved yet. LIFEOS will remember useful facts from chat.")
        else:
            for memory in memories:
                with st.expander(
                    f"{memory['category']} - {memory['content'][:60]}",
                    expanded=False,
                ):
                    content = st.text_area(
                        "Memory",
                        value=memory["content"],
                        key=f"memory_content_{memory['id']}",
                    )
                    col1, col2 = st.columns(2)
                    if col1.button(
                        "Save",
                        key=f"save_memory_{memory['id']}",
                        use_container_width=True,
                    ):
                        update_memory(
                            memory["id"],
                            {"content": content},
                        )
                        st.success("Memory updated.")
                        st.rerun()
                    if col2.checkbox(
                        "Confirm deletion",
                        key=f"confirm_memory_{memory['id']}",
                    ):
                        if st.button(
                            "Delete",
                            key=f"delete_memory_{memory['id']}",
                            use_container_width=True,
                        ):
                            delete_memory(memory["id"])
                            st.success("Memory deleted.")
                            st.rerun()
    except requests.HTTPError as error:
        st.error(f"Memory API error: {error}")
    except requests.RequestException as error:
        st.error(f"Could not connect to LIFEOS backend: {error}")
