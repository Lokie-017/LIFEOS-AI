
from datetime import datetime, timezone
from sqlalchemy import Date

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Date
)
from sqlalchemy.orm import relationship

from backend.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), default="")
    background = Column(Text, default="")
    interests = Column(Text, default="")
    goals = Column(Text, default="")
    preferences = Column(Text, default="")
    constraints = Column(Text, default="")

    updated_at = Column(DateTime(timezone=True), default=utc_now)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), default="New Conversation")

    created_at = Column(DateTime(timezone=True), default=utc_now)

    messages = relationship(
        "ChatMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ChatMessage.id"
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)

    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id"),
        nullable=False,
        index=True
    )

    role = Column(String(20), nullable=False)

    content = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utc_now)

    conversation = relationship(
        "Conversation",
        back_populates="messages"
    )



class PersonalMemory(Base):
    __tablename__ = "personal_memories"

    id = Column(Integer, primary_key=True, index=True)

    category = Column(String(50), nullable=False, index=True)

    content = Column(Text, nullable=False)

    importance = Column(Integer, default=3)

    confidence = Column(Integer, default=80)

    source_conversation_id = Column(
        Integer,
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )


class Goal(Base):
    __tablename__ = "goals"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    title = Column(
        String(200),
        nullable=False
    )

    description = Column(
        Text,
        default=""
    )

    category = Column(
        String(50),
        default="personal"
    )

    priority = Column(
        Integer,
        default=3
    )

    status = Column(
        String(20),
        default="active",
        index=True
    )

    start_date = Column(
        Date,
        nullable=True
    )

    target_date = Column(
        Date,
        nullable=True
    )

    progress = Column(
        Integer,
        default=0
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )

    milestones = relationship(
        "GoalMilestone",
        back_populates="goal",
        cascade="all, delete-orphan",
        order_by="GoalMilestone.sequence"
    )

class GoalMilestone(Base):
    __tablename__ = "goal_milestones"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    goal_id = Column(
        Integer,
        ForeignKey("goals.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    title = Column(
        String(200),
        nullable=False
    )

    description = Column(
        Text,
        default=""
    )

    sequence = Column(
        Integer,
        nullable=False
    )

    status = Column(
        String(20),
        default="pending",
        index=True
    )

    target_date = Column(
        Date,
        nullable=True
    )

    completed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )

    goal = relationship(
        "Goal",
        back_populates="milestones"
    )

class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)

    # Task information
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")
    category = Column(String(50), default="personal")

    # Task priority: 1 = low, 5 = very high
    priority = Column(Integer, default=3)

    # Task lifecycle
    status = Column(
        String(20),
        default="pending",
        nullable=False,
        index=True,
    )

    # Optional links to goals and milestones
    goal_id = Column(
        Integer,
        ForeignKey("goals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    milestone_id = Column(
        Integer,
        ForeignKey("goal_milestones.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Scheduling
    scheduled_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)

    # Time tracking
    estimated_minutes = Column(Integer, nullable=True)
    actual_minutes = Column(Integer, default=0)

    # Completion tracking
    completed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )


# ==========================================
# DAILY PLANNER MODELS
# ==========================================

class DailyPlan(Base):
    __tablename__ = "daily_plans"

    id = Column(Integer, primary_key=True, index=True)

    plan_date = Column(Date, nullable=False, unique=True, index=True)

    available_minutes = Column(Integer, nullable=False)

    day_start = Column(String(10), default="06:00")
    day_end = Column(String(10), default="22:00")

    status = Column(String(20), default="draft", nullable=False)

    notes = Column(Text, default="")

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )

    items = relationship(
        "DailyPlanItem",
        back_populates="daily_plan",
        cascade="all, delete-orphan",
        order_by="DailyPlanItem.start_time"
    )


class DailyPlanItem(Base):
    __tablename__ = "daily_plan_items"

    id = Column(Integer, primary_key=True, index=True)

    daily_plan_id = Column(
        Integer,
        ForeignKey("daily_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    task_id = Column(
        Integer,
        ForeignKey("tasks.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    title = Column(String(200), nullable=False)
    description = Column(Text, default="")

    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)

    priority = Column(Integer, default=3)

    status = Column(String(20), default="planned", nullable=False)

    ai_reason = Column(Text, default="")

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now
    )

    daily_plan = relationship(
        "DailyPlan",
        back_populates="items"
    )
