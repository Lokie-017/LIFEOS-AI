
import json
import logging
from groq import Groq

from backend.config import settings

LOGGER = logging.getLogger("lifeos.memory")


class MemoryExtractor:
    """
    Extracts useful, long-term personal information
    from user messages using Groq.
    """

    ALLOWED_CATEGORIES = {
        "personal_fact",
        "career_goal",
        "learning_goal",
        "project_goal",
        "preference",
        "skill",
        "commitment",
        "constraint",
        "experience",
        "other"
    }

    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is missing")

        self.client = Groq(
            api_key=settings.GROQ_API_KEY,
            timeout=settings.GROQ_TIMEOUT_SECONDS,
        )

        self.model = settings.GROQ_MODEL

    def extract(self, user_message: str) -> list:
        """
        Extract memories only from information explicitly
        provided by the user.

        Returns a list of validated memory dictionaries.
        """

        if not user_message or not user_message.strip():
            return []

        system_prompt = """
You are the Personal Memory Extraction Engine
for LIFEOS AI.

Your task is to identify useful, long-term personal
information explicitly stated by the user.

Extract information such as:
- Personal facts
- Career goals
- Learning goals
- Project goals
- Preferences
- Skills
- Commitments
- Constraints
- Important experiences

STRICT RULES:

1. Extract only information explicitly stated by the user.
2. Never invent or assume personal information.
3. Do not extract ordinary questions as memories.
4. Do not extract temporary information unless it
   represents an important commitment or event.
5. Do not treat the assistant's suggestions as user facts.
6. If the user expresses uncertainty, preserve that
   uncertainty in the memory.
7. Do not create duplicate memories within one response.
8. If there is nothing worth remembering, return
   an empty memories array.

Return valid JSON only, using this structure:

{
  "memories": [
    {
      "category": "career_goal",
      "content": "Wants to become an AI engineer",
      "importance": 5,
      "confidence": 95
    }
  ]
}

Allowed categories:
personal_fact, career_goal, learning_goal, project_goal,
preference, skill, commitment, constraint, experience, other

Importance must be an integer from 1 to 5.
Confidence must be an integer from 0 to 100.
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
                ],
                temperature=0,
                max_completion_tokens=300,
                response_format={"type": "json_object"}
            )

            result = response.choices[0].message.content

            if not result:
                return []

            parsed = json.loads(result)

            extracted = parsed.get("memories", [])

            if not isinstance(extracted, list):
                return []

            validated_memories = []

            for item in extracted:

                if not isinstance(item, dict):
                    continue

                category = item.get("category")
                content = item.get("content")

                if category not in self.ALLOWED_CATEGORIES:
                    continue

                if not isinstance(content, str) or not content.strip():
                    continue

                try:
                    importance = int(item.get("importance", 3))
                    confidence = int(item.get("confidence", 80))
                except (ValueError, TypeError):
                    continue

                validated_memories.append({
                    "category": category,
                    "content": content.strip(),
                    "importance": max(1, min(5, importance)),
                    "confidence": max(0, min(100, confidence))
                })

            return validated_memories

        except (json.JSONDecodeError, AttributeError, TypeError) as error:
            LOGGER.warning("Memory extraction returned invalid output: %s", error)
            return []
        except Exception as error:
            LOGGER.warning("Memory extraction failed: %s", type(error).__name__)
            return []
