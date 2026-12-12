from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.router import api_router
from backend.config import settings
from backend.database import create_database


@asynccontextmanager
async def lifespan(application: FastAPI):
    create_database()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Your Personal AI Life Tutor",
    lifespan=lifespan,
)

app.include_router(api_router)
