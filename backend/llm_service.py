
from pathlib import Path
import logging

from groq import Groq

from backend.config import settings


# --------------------------------------------------
# PROMPT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
LOGGER = logging.getLogger("lifeos.ai")

PROMPT_PATH = (
    BASE_DIR / "backend" / "prompts" / "system_prompt.txt"
)


# --------------------------------------------------
# LIFEOS AI SERVICE
# --------------------------------------------------

class LIFEOSAI:

    def __init__(self):

        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is missing")

        self.client = Groq(
            api_key=settings.GROQ_API_KEY,
            timeout=settings.GROQ_TIMEOUT_SECONDS,
        )

        self.model = settings.GROQ_MODEL

        if not PROMPT_PATH.exists():
            raise FileNotFoundError(
                f"System prompt not found: {PROMPT_PATH}"
            )

        self.system_prompt = PROMPT_PATH.read_text(
            encoding="utf-8"
        )

    # --------------------------------------------------
    # BUILD PERSONAL PROFILE CONTEXT
    # --------------------------------------------------

    def build_profile_context(self, profile):

        if not profile:

            return (
                "No personal profile has been provided yet."
            )

        return f"""
PERSONAL USER PROFILE

Name: {profile.name or "Not provided"}
Background: {profile.background or "Not provided"}
Interests: {profile.interests or "Not provided"}
Goals: {profile.goals or "Not provided"}
Preferences: {profile.preferences or "Not provided"}
Constraints: {profile.constraints or "Not provided"}

INSTRUCTIONS:

- Use profile information only when relevant.
- Treat it as user-provided information.
- Do not invent personal details.
- If information appears outdated, ask the user.
"""

    # --------------------------------------------------
    # BUILD RETRIEVED MEMORY CONTEXT
    # --------------------------------------------------

    def build_memory_context(self, memories):

        if not memories:

            return (
                "No stored personal memories are available."
            )

        memory_lines = []

        for memory in memories:

            category = getattr(
                memory,
                "category",
                "general"
            )

            content = getattr(
                memory,
                "content",
                ""
            )

            if content:

                memory_lines.append(
                    f"- [{category}] {content}"
                )

        if not memory_lines:

            return "No valid personal memories were retrieved."

        return """
RETRIEVED PERSONAL MEMORIES

The following information was previously provided by
the user and stored by LIFEOS.

INSTRUCTIONS:

- Use relevant memories when answering.
- Do not assume every memory is still current.
- If memories conflict or appear outdated, ask the user.
- Do not invent additional personal facts.
- Ignore memories that are unrelated to the current question.

""" + "\n".join(memory_lines)

    # --------------------------------------------------
    # GENERATE AI RESPONSE
    # --------------------------------------------------

    def generate_response(
        self,
        messages,
        profile=None,
        memories=None,
        planning_context=None,
    ):

        # Build user profile context.
        profile_context = self.build_profile_context(
            profile
        )

        # Build retrieved memory context.
        memory_context = self.build_memory_context(
            memories or []
        )

        # Combine all system instructions.
        system_message = f"""
{self.system_prompt}

--------------------------------
PERSONAL PROFILE
--------------------------------

{profile_context}

--------------------------------
RETRIEVED PERSONAL MEMORIES
--------------------------------

{memory_context}

--------------------------------
CURRENT LIFE CONTEXT
--------------------------------

Use only relevant information below. Treat it as current stored
application data, not as completed activity or achievement:

{planning_context or "No additional goal, task, or planning context is available."}
"""

        # Prepare conversation history.
        conversation_messages = [
            {
                "role": "system",
                "content": system_message
            }
        ]

        for message in messages:

            role = message.role
            content = message.content

            if role not in ("user", "assistant"):
                continue

            conversation_messages.append({
                "role": role,
                "content": content
            })

        # Send request to Groq.
        response = self.client.chat.completions.create(
            model=self.model,
            messages=conversation_messages,
            temperature=0.7,
            max_completion_tokens=700
        )

        # Extract response.
        answer = response.choices[0].message.content

        if not answer:

            raise RuntimeError(
                "Groq returned an empty response"
            )

        return answer
