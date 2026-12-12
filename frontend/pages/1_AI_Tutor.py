
import streamlit as st
import requests

from frontend.utils.api import (
    send_message,
    get_all_conversations,
    get_conversation,
    delete_conversation,
)


st.title("🧠 Your Personal AI Tutor")

st.caption(
    "Think better. Plan smarter. Grow continuously."
)

st.divider()


# ----------------------------------
# SESSION STATE
# ----------------------------------

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_initialized" not in st.session_state:
    st.session_state.chat_initialized = False


# ----------------------------------
# RESTORE LATEST CONVERSATION
# ----------------------------------

def restore_latest_conversation():

    try:
        conversations = get_all_conversations()

        if not conversations:
            st.session_state.conversation_id = None
            st.session_state.messages = []
            return

        latest = conversations[0]

        conversation_id = latest["id"]

        conversation = get_conversation(
            conversation_id
        )

        st.session_state.conversation_id = conversation_id

        restored_messages = []

        for message in conversation.get("messages", []):

            if message.get("role") in (
                "user",
                "assistant"
            ):

                restored_messages.append({
                    "role": message["role"],
                    "content": message["content"]
                })

        st.session_state.messages = restored_messages

    except requests.RequestException as error:
        st.warning(
            f"Could not restore previous conversation: {error}"
        )


if not st.session_state.chat_initialized:

    restore_latest_conversation()

    st.session_state.chat_initialized = True


# ----------------------------------
# SIDEBAR CONVERSATION CONTROLS
# ----------------------------------

with st.sidebar:

    st.subheader("Chat Controls")

    if st.button(
        "➕ New Conversation",
        use_container_width=True
    ):

        st.session_state.conversation_id = None
        st.session_state.messages = []

        st.rerun()

    if st.session_state.conversation_id:

        st.caption(
            f"Active conversation: "
            f"#{st.session_state.conversation_id}"
        )

    else:
        st.caption("New conversation")

    if st.session_state.conversation_id:
        confirm_delete = st.checkbox(
            "Confirm conversation deletion",
            key="confirm_conversation_delete",
        )
        if confirm_delete and st.button(
            "Delete conversation",
            use_container_width=True,
            type="secondary",
        ):
            delete_conversation(st.session_state.conversation_id)
            st.session_state.conversation_id = None
            st.session_state.messages = []
            st.session_state.chat_initialized = False
            st.rerun()


# ----------------------------------
# DISPLAY CHAT HISTORY
# ----------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# ----------------------------------
# CHAT INPUT
# ----------------------------------

user_input = st.chat_input(
    "Tell me what's on your mind..."
)


if user_input:

    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):

        with st.spinner("LIFEOS is thinking..."):

            try:

                result = send_message(
                    user_input,
                    st.session_state.conversation_id
                )

                st.session_state.conversation_id = (
                    result["conversation_id"]
                )

                answer = result["ai_response"]

                st.markdown(answer)

                st.caption(
                    f"AI Model: {result.get('model', 'Groq')}"
                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

            except requests.HTTPError as error:
                detail = "The LIFEOS service could not complete your request."
                if error.response is not None:
                    try:
                        detail = error.response.json().get("detail", detail)
                    except ValueError:
                        pass
                st.error(detail)

                # Remove the failed user message from
                # local chat history.
                st.session_state.messages.pop()

            except requests.RequestException as error:

                st.error(
                    f"Backend connection error: {error}"
                )

                st.session_state.messages.pop()

            except Exception as error:

                st.error(
                    f"Unexpected error: {error}"
                )

                st.session_state.messages.pop()
