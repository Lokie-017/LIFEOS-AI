
import os
import requests
from urllib.parse import urlencode

from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


def api_get(path, timeout=30):
    response = requests.get(
        f"{API_URL}{path}",
        timeout=timeout
    )
    response.raise_for_status()
    return response.json()


def api_post(path, payload, timeout=120):
    response = requests.post(
        f"{API_URL}{path}",
        json=payload,
        timeout=timeout
    )
    response.raise_for_status()
    return response.json()


def api_put(path, payload, timeout=30):
    response = requests.put(
        f"{API_URL}{path}",
        json=payload,
        timeout=timeout
    )
    response.raise_for_status()
    return response.json()


def api_patch(path, payload, timeout=30):
    response = requests.patch(
        f"{API_URL}{path}",
        json=payload,
        timeout=timeout
    )
    response.raise_for_status()
    return response.json()


def api_delete(path, timeout=30):
    response = requests.delete(
        f"{API_URL}{path}",
        timeout=timeout
    )
    response.raise_for_status()

    if response.content:
        return response.json()

    return {"success": True}


# PROFILE APIs

def get_profile():
    return api_get("/api/profile")


def update_profile(data):
    return api_put("/api/profile", data)


# CHAT APIs

def send_message(message, conversation_id=None):
    payload = {
        "message": message,
        "conversation_id": conversation_id
    }

    return api_post("/api/chat", payload)


def get_all_conversations():
    return api_get("/api/conversations")


def get_conversation(conversation_id):
    return api_get(
        f"/api/conversations/{conversation_id}"
    )


def delete_conversation(conversation_id):
    return api_delete(f"/api/conversations/{conversation_id}")


def get_weekly_review(week_start=None):
    path = "/api/weekly-review"
    if week_start:
        path += f"?week_start={week_start}"
    return api_get(path)


def get_decision_support(decision, context=""):
    return api_post(
        "/api/decision-support",
        {"decision": decision, "context": context},
        timeout=180,
    )


# MEMORY APIs

def get_all_memories():
    return api_get("/api/memories")


def update_memory(memory_id, data):
    return api_patch(
        f"/api/memories/{memory_id}",
        data
    )


def delete_memory(memory_id):
    return api_delete(
        f"/api/memories/{memory_id}"
    )


# =========================================================
# GOAL MANAGEMENT
# =========================================================

def get_all_goals(status=None):
    path = "/api/goals"

    if status:
        path += f"?status={status}"

    return api_get(path)


def create_goal(data):
    return api_post("/api/goals", data)


def update_goal(goal_id, data):
    return api_patch(f"/api/goals/{goal_id}", data)


def delete_goal(goal_id):
    return api_delete(f"/api/goals/{goal_id}")


# =========================================================
# GOAL INTELLIGENCE
# =========================================================

def analyze_goal(goal_id):
    return api_post(
        f"/api/goals/{goal_id}/analyze",
        {},
        timeout=180,
    )


# =========================================================
# GOAL MILESTONES
# =========================================================

def get_goal_milestones(goal_id):
    return api_get(f"/api/goals/{goal_id}/milestones")


def approve_goal_milestones(goal_id, milestones):
    return api_post(
        f"/api/goals/{goal_id}/milestones/approve",
        {"milestones": milestones},
        timeout=30,
    )


def update_goal_milestone(goal_id, milestone_id, data):
    return api_patch(
        f"/api/goals/{goal_id}/milestones/{milestone_id}",
        data,
    )


def delete_goal_milestone(goal_id, milestone_id):
    return api_delete(
        f"/api/goals/{goal_id}/milestones/{milestone_id}"
    )

# ==========================================
# TASK MANAGEMENT API HELPERS
# ==========================================

def get_all_tasks(
    status=None,
    goal_id=None,
    milestone_id=None,
    scheduled_date=None,
    due_date=None,
    search=None,
    sort="created_desc",
):
    params = {}

    if status:
        params["status"] = status
    if goal_id is not None:
        params["goal_id"] = goal_id
    if milestone_id is not None:
        params["milestone_id"] = milestone_id
    if scheduled_date:
        params["scheduled_date"] = str(scheduled_date)
    if due_date:
        params["due_date"] = str(due_date)
    if search:
        params["search"] = search
    if sort:
        params["sort"] = sort

    query_string = urlencode(params)
    path = f"/api/tasks?{query_string}" if query_string else "/api/tasks"

    return api_get(path)


def create_task(data):
    return api_post("/api/tasks", data)


def get_task(task_id):
    return api_get(f"/api/tasks/{task_id}")


def update_task(task_id, data):
    return api_patch(f"/api/tasks/{task_id}", data)


def delete_task(task_id):
    return api_delete(f"/api/tasks/{task_id}")

# ==========================================
# DAILY PLANNER API FUNCTIONS
# Add these below your existing API functions
# ==========================================

def create_daily_plan(data):
    return api_post("/api/daily-plans", data)





def get_daily_plans(plan_date=None, status=None):
    params = {}

    if plan_date:
        params["plan_date"] = str(plan_date)

    if status:
        params["status"] = status

    if params:
        query_string = urlencode(params)
        endpoint = f"/api/daily-plans?{query_string}"
    else:
        endpoint = "/api/daily-plans"

    return api_get(endpoint)


def get_daily_plan(plan_id):
    return api_get(f"/api/daily-plans/{plan_id}")


def generate_daily_schedule(plan_id):
    return api_post(f"/api/daily-plans/{plan_id}/generate", {})


def approve_daily_schedule(plan_id, items):
    return api_post(
        f"/api/daily-plans/{plan_id}/approve",
        {"items": items}
    )


def update_daily_plan_item(plan_id, item_id, data):
    return api_patch(
        f"/api/daily-plans/{plan_id}/items/{item_id}",
        data
    )


def delete_daily_plan_item(plan_id, item_id):
    return api_delete(
        f"/api/daily-plans/{plan_id}/items/{item_id}"
    )


def delete_daily_plan(plan_id):
    return api_delete(f"/api/daily-plans/{plan_id}")