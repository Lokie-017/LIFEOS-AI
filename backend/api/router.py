from fastapi import APIRouter

from backend.api.routes import (
    chat,
    daily_plans,
    goals,
    health,
    insights,
    memories,
    profile,
    tasks,
)


api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(profile.router)
api_router.include_router(chat.router)
api_router.include_router(memories.router)
api_router.include_router(goals.router)
api_router.include_router(tasks.router)
api_router.include_router(daily_plans.router)
api_router.include_router(insights.router)
