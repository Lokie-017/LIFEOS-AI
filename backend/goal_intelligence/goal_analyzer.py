
import json
from groq import Groq

from backend.config import settings


class GoalAnalyzer:
    """
    Uses Groq to understand a user's goal and generate
    a structured, practical milestone roadmap.

    This class only generates suggestions.
    It does not save anything to the database.
    """

    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is missing")

        self.client = Groq(
            api_key=settings.GROQ_API_KEY,
            timeout=settings.GROQ_TIMEOUT_SECONDS,
        )
        self.model = settings.GROQ_MODEL

    @staticmethod
    def _get_value(obj, field, default=""):
        """Read a field from either a dictionary or an object."""
        if isinstance(obj, dict):
            return obj.get(field, default)

        return getattr(obj, field, default)

    def _build_context(self, goal, profile=None, memories=None):
        """Prepare the user's goal and personal context for the AI."""

        goal_context = {
            "title": self._get_value(goal, "title"),
            "description": self._get_value(goal, "description"),
            "category": self._get_value(goal, "category", "personal"),
            "priority": self._get_value(goal, "priority", 3),
            "start_date": str(self._get_value(goal, "start_date") or ""),
            "target_date": str(self._get_value(goal, "target_date") or ""),
        }

        profile_context = {}

        if profile:
            profile_fields = [
                "name",
                "background",
                "interests",
                "goals",
                "preferences",
                "constraints",
            ]

            for field in profile_fields:
                value = self._get_value(profile, field, None)
                if value:
                    profile_context[field] = str(value)

        memory_context = []

        for memory in memories or []:
            content = self._get_value(memory, "content", "")
            category = self._get_value(memory, "category", "other")

            if content:
                memory_context.append({
                    "category": str(category),
                    "content": str(content),
                })

        return {
            "goal": goal_context,
            "profile": profile_context,
            "memories": memory_context,
        }

    def analyze_goal(self, goal, profile=None, memories=None):
        """
        Generate a milestone roadmap for a goal.

        Returns:
            {
                "goal_summary": str,
                "strategy": str,
                "milestones": [
                    {
                        "title": str,
                        "description": str,
                        "sequence": int,
                        "suggested_days_from_start": int
                    }
                ]
            }
        """

        context = self._build_context(
            goal=goal,
            profile=profile,
            memories=memories,
        )

        prompt = f"""
You are LIFEOS AI, an intelligent personal goal-planning assistant.

Your task is to analyze the user's goal and create a realistic,
personalized milestone roadmap.

USER CONTEXT:
{json.dumps(context, ensure_ascii=False, indent=2)}

INSTRUCTIONS:

1. Understand the actual goal before creating a plan.
2. Consider the user's background, skills, constraints and memories.
3. Create between 3 and 8 milestones.
4. Arrange milestones in a logical sequence.
5. Make each milestone specific and achievable.
6. Avoid vague milestones such as "Work hard" or "Keep learning".
7. Give every milestone a useful description.
8. suggested_days_from_start must be a positive integer.
9. Spread the milestones realistically across the available goal duration.
10. If no target date is provided, suggest a reasonable timeline.
11. Do not invent user skills, achievements or personal facts.
12. Do not promise guaranteed results.
13. Do not include markdown or explanations outside the JSON.

Return ONLY valid JSON in this exact structure:

{{
    "goal_summary": "A short explanation of the goal",
    "strategy": "A practical overall strategy",
    "milestones": [
        {{
            "title": "Milestone title",
            "description": "What the user should accomplish",
            "sequence": 1,
            "suggested_days_from_start": 30
        }}
    ]
}}
"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are LIFEOS Goal Intelligence. "
                        "Return valid JSON only. Be realistic and practical."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.4,
            max_completion_tokens=1200,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content

        if not content:
            raise RuntimeError("Groq returned an empty goal analysis.")

        try:
            result = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "The AI returned invalid JSON. Please try again."
            ) from exc

        return self._validate_result(result)

    @staticmethod
    def _validate_result(result):
        """Validate the AI response before returning it."""

        if not isinstance(result, dict):
            raise ValueError("Invalid goal analysis format.")

        summary = result.get("goal_summary")
        strategy = result.get("strategy")
        milestones = result.get("milestones")

        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("Goal summary is missing.")

        if not isinstance(strategy, str) or not strategy.strip():
            raise ValueError("Goal strategy is missing.")

        if not isinstance(milestones, list):
            raise ValueError("Milestones must be a list.")

        if not 3 <= len(milestones) <= 8:
            raise ValueError("AI must generate between 3 and 8 milestones.")

        validated_milestones = []

        for index, milestone in enumerate(milestones, start=1):
            if not isinstance(milestone, dict):
                raise ValueError("Invalid milestone format.")

            title = milestone.get("title")
            description = milestone.get("description")
            days = milestone.get("suggested_days_from_start")

            if not isinstance(title, str) or not title.strip():
                raise ValueError(f"Milestone {index} has no valid title.")

            if not isinstance(description, str) or not description.strip():
                raise ValueError(
                    f"Milestone {index} has no valid description."
                )

            if isinstance(days, bool) or not isinstance(days, int) or days < 1:
                raise ValueError(
                    f"Milestone {index} has an invalid suggested timeline."
                )

            validated_milestones.append({
                "title": title.strip()[:200],
                "description": description.strip(),
                "sequence": index,
                "suggested_days_from_start": days,
            })

        return {
            "goal_summary": summary.strip(),
            "strategy": strategy.strip(),
            "milestones": validated_milestones,
        }
