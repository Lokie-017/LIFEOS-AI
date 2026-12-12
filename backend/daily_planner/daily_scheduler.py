
import json
from datetime import datetime, timedelta

from groq import Groq

from backend.config import settings


class DailyScheduler:

    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is missing")

        self.client = Groq(
            api_key=settings.GROQ_API_KEY,
            timeout=settings.GROQ_TIMEOUT_SECONDS,
        )
        self.model = settings.GROQ_MODEL

    def build_context(
        self,
        plan,
        tasks,
        goals,
        milestones,
        memories,
        profile=None,
    ):
        """Prepare relevant personal context for the AI."""

        task_data = []

        for task in tasks:
            task_data.append({
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "category": task.category,
                "priority": task.priority,
                "status": task.status,
                "goal_id": task.goal_id,
                "milestone_id": task.milestone_id,
                "due_date": (
                    task.due_date.isoformat()
                    if task.due_date else None
                ),
                "estimated_minutes": task.estimated_minutes,
            })

        goal_data = [
            {
                "id": goal.id,
                "title": goal.title,
                "description": goal.description,
                "priority": goal.priority,
                "progress": goal.progress,
            }
            for goal in goals
        ]

        milestone_data = [
            {
                "id": milestone.id,
                "goal_id": milestone.goal_id,
                "title": milestone.title,
                "description": milestone.description,
                "status": milestone.status,
                "target_date": (
                    milestone.target_date.isoformat()
                    if milestone.target_date else None
                ),
            }
            for milestone in milestones
        ]

        memory_data = [
            {
                "category": memory.category,
                "content": memory.content,
                "importance": memory.importance,
            }
            for memory in memories
        ]

        profile_data = {}

        if profile:
            profile_data = {
                "name": getattr(profile, "name", None),
                "background": getattr(profile, "background", None),
                "interests": getattr(profile, "interests", None),
                "goals": getattr(profile, "goals", None),
                "preferences": getattr(profile, "preferences", None),
                "constraints": getattr(profile, "constraints", None),
            }

        return {
            "planning_date": plan.plan_date.isoformat(),
            "available_minutes": plan.available_minutes,
            "day_start": plan.day_start,
            "day_end": plan.day_end,
            "personal_profile": profile_data,
            "active_goals": goal_data,
            "goal_milestones": milestone_data,
            "available_tasks": task_data,
            "personal_memories": memory_data,
        }

    def build_prompt(self, context):

        return f"""
You are LIFEOS, an intelligent personal daily planning engine.

Your responsibility is to create a realistic and useful daily schedule.

USER CONTEXT:
{json.dumps(context, ensure_ascii=False, default=str)}

SCHEDULING RULES:

1. Only schedule tasks supplied in available_tasks.
2. Never invent task IDs or task titles.
3. Prioritize tasks using:
   - Task priority.
   - Goal importance.
   - Due dates.
   - Milestone relevance.
4. Respect the available_minutes limit.
5. Respect day_start and day_end.
6. Do not create overlapping activities.
7. Use realistic durations.
8. Use estimated_minutes when available.
9. If duration is unavailable, estimate a reasonable duration.
10. Leave reasonable breaks between demanding activities.
11. Do not schedule cancelled or completed tasks.
12. Do not schedule the same task twice.
13. Explain briefly why each task was selected.
14. Do not force every task into the schedule.
15. Return fewer activities if the available time is insufficient.

IMPORTANT:
- Use the exact supplied task IDs.
- Use null task_id only if a non-task activity is genuinely necessary.
- Prefer existing tasks over invented activities.
- Never claim that a task is completed.
- Suggestions must remain suggestions until the user approves them.

Return ONLY valid JSON in this structure:

{{
    "daily_summary": "Short explanation of the plan",
    "strategy": "Planning strategy",
    "total_scheduled_minutes": 120,
    "activities": [
        {{
            "task_id": 1,
            "title": "Learn Python",
            "description": "Practise Python functions",
            "start_time": "2026-12-11T09:00:00",
            "end_time": "2026-12-11T10:00:00",
            "priority": 5,
            "ai_reason": "Supports an important learning goal"
        }}
    ]
}}
"""

    def validate_schedule(self, result, context):

        if not isinstance(result, dict):
            raise ValueError("AI returned an invalid JSON object")

        activities = result.get("activities")

        if not isinstance(activities, list):
            raise ValueError("AI response is missing activities")

        available_tasks = {
            task["id"]: task
            for task in context["available_tasks"]
        }

        scheduled_task_ids = set()
        intervals = []
        total_minutes = 0

        planning_date = datetime.fromisoformat(
            context["planning_date"]
        ).date()

        start_limit = datetime.combine(
            planning_date,
            datetime.strptime(
                context["day_start"], "%H:%M"
            ).time()
        )

        end_limit = datetime.combine(
            planning_date,
            datetime.strptime(
                context["day_end"], "%H:%M"
            ).time()
        )

        validated_activities = []

        for activity in activities:

            if not isinstance(activity, dict):
                raise ValueError("Invalid activity format")

            task_id = activity.get("task_id")

            if task_id is not None:
                if task_id not in available_tasks:
                    raise ValueError(
                        f"AI selected unknown task ID: {task_id}"
                    )

                if task_id in scheduled_task_ids:
                    raise ValueError(
                        f"AI scheduled task {task_id} more than once"
                    )

                scheduled_task_ids.add(task_id)

                # Use the real task title, not an invented title.
                activity["title"] = available_tasks[task_id]["title"]

            start = datetime.fromisoformat(activity["start_time"])
            end = datetime.fromisoformat(activity["end_time"])

            if start.tzinfo is not None or end.tzinfo is not None:
                raise ValueError(
                    "AI schedule must use timezone-naive local times"
                )

            if start.date() != planning_date or end.date() != planning_date:
                raise ValueError(
                    "Activity is outside the planning date"
                )

            if end <= start:
                raise ValueError("Invalid activity duration")

            if start < start_limit or end > end_limit:
                raise ValueError(
                    "Activity is outside the planning window"
                )

            for previous_start, previous_end in intervals:
                if start < previous_end and end > previous_start:
                    raise ValueError(
                        "AI generated overlapping activities"
                    )

            intervals.append((start, end))

            duration = int((end - start).total_seconds() / 60)
            total_minutes += duration

            if duration <= 0:
                raise ValueError("Activity duration must be positive")

            priority = activity.get("priority", 3)

            if not isinstance(priority, int) or not 1 <= priority <= 5:
                raise ValueError("Invalid activity priority")

            validated_activities.append({
                "task_id": task_id,
                "title": activity["title"],
                "description": activity.get("description", ""),
                "start_time": start.isoformat(),
                "end_time": end.isoformat(),
                "priority": priority,
                "ai_reason": activity.get("ai_reason", ""),
            })

        if total_minutes > context["available_minutes"]:
            raise ValueError(
                "AI schedule exceeds available minutes"
            )

        result["activities"] = validated_activities
        result["total_scheduled_minutes"] = total_minutes

        return result

    
    
    def generate_schedule(
        self,
        plan,
        tasks,
        goals,
        milestones,
        memories,
        profile=None,
    ):
        """
        Generate, validate and enhance the daily schedule.
        """

        context = self.build_context(
            plan=plan,
            tasks=tasks,
            goals=goals,
            milestones=milestones,
            memories=memories,
            profile=profile,
        )

        prompt = self.build_prompt(context)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are the LIFEOS daily scheduling engine. "
                        "Return only valid JSON."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.2,
            max_completion_tokens=1500,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content

        if not content:
            raise RuntimeError(
                "Groq returned an empty scheduling response"
            )

        try:
            result = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Groq returned invalid JSON"
            ) from error

        validated_result = self.validate_schedule(
            result,
            context,
        )

        validated_result["activities"] = (
            self.insert_automatic_breaks(
                validated_result["activities"],
                plan,
            )
        )

        validated_result["break_count"] = sum(
            1
            for activity in validated_result["activities"]
            if activity.get("title") == "Short Rest Break"
        )

        return validated_result


# =====================================================
# AUTOMATIC BREAK INSERTION
# =====================================================

    def insert_automatic_breaks(self, activities, plan):
        return insert_automatic_breaks(activities, plan)


def insert_automatic_breaks(activities, plan):
    """
    Insert a 10-minute break after approximately
    90 minutes of continuous focused work.

    Natural gaps of 10 minutes or more reset the
    continuous focus counter.

    Upcoming activities are shifted when necessary,
    provided they still fit within the planning window.
    """

    BREAK_MINUTES = 10
    FOCUS_LIMIT_MINUTES = 90

    if len(activities) < 2:
        return activities

    # Sort activities chronologically and copy them.
    scheduled = [
        dict(activity)
        for activity in sorted(
            activities,
            key=lambda item: datetime.fromisoformat(
                item["start_time"]
            ),
        )
    ]

    day_end = datetime.combine(
        plan.plan_date,
        datetime.strptime(
            plan.day_end,
            "%H:%M",
        ).time(),
    )

    result = []

    continuous_focus = 0
    previous_activity_end = None

    for index, activity in enumerate(scheduled):

        start = datetime.fromisoformat(
            activity["start_time"]
        )

        end = datetime.fromisoformat(
            activity["end_time"]
        )

        # Reset focus counter if there was already
        # a natural break of at least 10 minutes.
        if previous_activity_end is not None:

            natural_gap = (
                start - previous_activity_end
            ).total_seconds() / 60

            if natural_gap >= BREAK_MINUTES:
                continuous_focus = 0

        # Add current activity.
        result.append(activity)

        duration = int(
            (end - start).total_seconds() / 60
        )

        continuous_focus += duration
        previous_activity_end = end

        # Insert a break only if another activity follows.
        if (
            continuous_focus >= FOCUS_LIMIT_MINUTES
            and index < len(scheduled) - 1
        ):

            next_start = datetime.fromisoformat(
                scheduled[index + 1]["start_time"]
            )

            break_start = end

            break_end = break_start + timedelta(
                minutes=BREAK_MINUTES
            )

            # Determine how much upcoming activities
            # must be shifted to create the break.
            shift_seconds = max(
                0,
                (break_end - next_start).total_seconds(),
            )

            # Round up to a whole minute.
            shift_minutes = int(
                (shift_seconds + 59) // 60
            )

            # Check whether the complete remaining
            # schedule will fit within the planning window.
            shifted_last_end = (
                datetime.fromisoformat(
                    scheduled[-1]["end_time"]
                )
                + timedelta(minutes=shift_minutes)
            )

            if shifted_last_end <= day_end:

                # Shift all upcoming activities.
                if shift_minutes > 0:

                    for future_index in range(
                        index + 1,
                        len(scheduled),
                    ):

                        future = scheduled[future_index]

                        future["start_time"] = (
                            datetime.fromisoformat(
                                future["start_time"]
                            )
                            + timedelta(
                                minutes=shift_minutes
                            )
                        ).isoformat()

                        future["end_time"] = (
                            datetime.fromisoformat(
                                future["end_time"]
                            )
                            + timedelta(
                                minutes=shift_minutes
                            )
                        ).isoformat()

                # Add automatic break.
                result.append({
                    "task_id": None,
                    "title": "Short Rest Break",
                    "description": (
                        "Take a 10-minute break. "
                        "Stretch, hydrate and rest your eyes "
                        "before the next session."
                    ),
                    "start_time": break_start.isoformat(),
                    "end_time": break_end.isoformat(),
                    "priority": 1,
                    "ai_reason": (
                        "Automatically scheduled after "
                        "approximately 90 minutes of focused work."
                    ),
                })

                # Reset focus after the break.
                continuous_focus = 0
                previous_activity_end = break_end

    # Return activities in chronological order.
    result.sort(
        key=lambda item: datetime.fromisoformat(
            item["start_time"]
        )
    )

    return result
