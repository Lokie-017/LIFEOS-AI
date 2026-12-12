
from datetime import datetime, date
from typing import Optional
from typing import List
from pydantic import BaseModel, Field


class ProfileUpdate(BaseModel):
    name: str = Field(default="", max_length=100)
    background: str = ""
    interests: str = ""
    goals: str = ""
    preferences: str = ""
    constraints: str = ""


class ProfileResponse(ProfileUpdate):
    id: int
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class MemoryUpdate(BaseModel):
    category: str | None = None
    content: str | None = None
    importance: int | None = Field(default=None, ge=1, le=5)
    confidence: int | None = Field(default=None, ge=0, le=100)


class GoalCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    category: str = "personal"
    priority: int = Field(default=3, ge=1, le=5)
    status: str = "active"
    start_date: date | None = None
    target_date: date | None = None
    progress: int = Field(default=0, ge=0, le=100)


class GoalUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    category: str | None = None
    priority: int | None = Field(default=None, ge=1, le=5)
    status: str | None = None
    start_date: date | None = None
    target_date: date | None = None
    progress: int | None = Field(default=None, ge=0, le=100)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    conversation_id: Optional[int] = None


class ChatResponse(BaseModel):
    conversation_id: int
    user_message: str
    ai_response: str
    model: str


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ConversationResponse(BaseModel):
    id: int
    title: str
    created_at: Optional[datetime] = None
    messages: list[MessageResponse]

    model_config = {"from_attributes": True}



# =========================================================
# GOAL MILESTONE SCHEMAS
# =========================================================

class MilestoneCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    sequence: int = Field(ge=1)
    status: str = "pending"
    target_date: date | None = None


class MilestoneUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=200
    )
    description: str | None = None
    sequence: int | None = Field(default=None, ge=1)
    status: str | None = None
    target_date: date | None = None


class MilestoneResponse(BaseModel):
    id: int
    goal_id: int
    title: str
    description: str
    sequence: int
    status: str
    target_date: date | None = None
    completed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}






class MilestoneApprovalItem(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    sequence: int = Field(ge=1)
    suggested_days_from_start: int = Field(ge=1, le=3650)


class MilestoneApprovalRequest(BaseModel):
    milestones: list[MilestoneApprovalItem] = Field(
        min_length=1,
        max_length=8,
    )

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    category: str = "personal"

    priority: int = Field(default=3, ge=1, le=5)
    status: str = "pending"

    goal_id: int | None = None
    milestone_id: int | None = None

    scheduled_date: date | None = None
    due_date: date | None = None

    estimated_minutes: int | None = Field(
        default=None,
        ge=1,
        le=1440,
    )


class TaskUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
    )

    description: str | None = None
    category: str | None = None

    priority: int | None = Field(
        default=None,
        ge=1,
        le=5,
    )

    status: str | None = None

    goal_id: int | None = None
    milestone_id: int | None = None

    scheduled_date: date | None = None
    due_date: date | None = None

    estimated_minutes: int | None = Field(
        default=None,
        ge=1,
        le=1440,
    )

    actual_minutes: int | None = Field(
        default=None,
        ge=0,
    )


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    category: str
    priority: int
    status: str

    goal_id: int | None = None
    milestone_id: int | None = None

    scheduled_date: date | None = None
    due_date: date | None = None

    estimated_minutes: int | None = None
    actual_minutes: int

    completed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}

# ==========================================
# DAILY PLANNER SCHEMAS
# ==========================================

class DailyPlanCreate(BaseModel):
    plan_date: date
    available_minutes: int = Field(ge=1, le=1440)
    day_start: str = "06:00"
    day_end: str = "22:00"
    notes: str = ""


class DailyPlanItemCreate(BaseModel):
    task_id: int | None = None
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    start_time: datetime
    end_time: datetime
    priority: int = Field(default=3, ge=1, le=5)
    ai_reason: str = ""


class DailyPlanItemResponse(BaseModel):
    id: int
    daily_plan_id: int
    task_id: int | None = None
    title: str
    description: str
    start_time: datetime
    end_time: datetime
    priority: int
    status: str
    ai_reason: str
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class DailyPlanResponse(BaseModel):
    id: int
    plan_date: date
    available_minutes: int
    day_start: str
    day_end: str
    status: str
    notes: str
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}



# ==========================================
# DAILY PLANNER API SCHEMAS - ADDITIONS
# ==========================================

class DailyPlanItemUpdate(BaseModel):
    status: str | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    priority: int | None = Field(default=None, ge=1, le=5)
    start_time: datetime | None = None
    end_time: datetime | None = None


class DailyPlanDetailResponse(DailyPlanResponse):
    items: list[DailyPlanItemResponse] = []


class DailyPlanApprovalItem(BaseModel):
    task_id: Optional[int] = None
    title: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    start_time: datetime
    end_time: datetime
    priority: int = Field(default=3, ge=1, le=5)
    ai_reason: str = ""


class DailyPlanApprovalRequest(BaseModel):
    items: list[DailyPlanApprovalItem]


class DecisionSupportRequest(BaseModel):
    decision: str = Field(min_length=1, max_length=5000)
    context: str = ""