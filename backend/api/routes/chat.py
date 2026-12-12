from fastapi import APIRouter, Depends, HTTPException
import logging
from sqlalchemy.orm import Session, joinedload

from backend.config import settings
from backend.database import get_db
from backend.llm_service import LIFEOSAI
from backend.memory.memory_extractor import MemoryExtractor
from backend.memory.memory_manager import MemoryManager
from backend.models import ChatMessage, Conversation, UserProfile
from backend.schemas import ChatRequest, ChatResponse, ConversationResponse
from backend.services.chat_context_service import build_chat_context


router = APIRouter()
LOGGER = logging.getLogger("lifeos.chat")


def get_or_create_profile(db: Session):
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile()
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    if request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = Conversation(title=message[:60])
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    db.add(ChatMessage(conversation_id=conversation.id, role="user", content=message))
    db.commit()

    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation.id)
        .order_by(ChatMessage.id.desc())
        .limit(20)
        .all()
    )
    history.reverse()

    profile = get_or_create_profile(db)
    try:
        chat_context = build_chat_context(db, message)
    except Exception as error:
        LOGGER.warning("Chat context retrieval failed: %s", type(error).__name__)
        chat_context = {
            "memories": [],
            "active_goals": [],
            "active_milestones": [],
            "pending_tasks": [],
            "today_plan": None,
        }

    memories = chat_context["memories"]
    planning_context = (
        "Active goals:\n"
        f"{chat_context['active_goals']}\n\n"
        "Active milestones:\n"
        f"{chat_context['active_milestones']}\n\n"
        "Pending tasks:\n"
        f"{chat_context['pending_tasks']}\n\n"
        "Today's plan:\n"
        f"{chat_context['today_plan']}"
    )

    try:
        answer = LIFEOSAI().generate_response(
            messages=history,
            profile=profile,
            memories=memories,
            planning_context=planning_context,
        )
    except Exception as error:
        db.rollback()
        LOGGER.error("Chat Groq request failed: %s", type(error).__name__)
        raise HTTPException(status_code=502, detail="AI service failed. Please try again.")

    db.add(ChatMessage(conversation_id=conversation.id, role="assistant", content=answer))
    db.commit()

    try:
        extracted = MemoryExtractor().extract(message)
        if extracted:
            MemoryManager().save_memories(
                db=db,
                memories=extracted,
                conversation_id=conversation.id,
            )
    except Exception as error:
        db.rollback()
        LOGGER.warning("Memory extraction failed: %s", type(error).__name__)

    return ChatResponse(
        conversation_id=conversation.id,
        user_message=message,
        ai_response=answer,
        model=settings.GROQ_MODEL,
    )


@router.get("/api/conversations")
def list_conversations(db: Session = Depends(get_db)):
    conversations = (
        db.query(Conversation)
        .order_by(Conversation.id.desc())
        .limit(50)
        .all()
    )
    return [
        {"id": item.id, "title": item.title, "created_at": item.created_at}
        for item in conversations
    ]


@router.get("/api/conversations/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: int, db: Session = Depends(get_db)):
    conversation = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conversation_id)
        .first()
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.delete("/api/conversations/{conversation_id}")
def delete_conversation(conversation_id: int, db: Session = Depends(get_db)):
    conversation = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id)
        .first()
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conversation)
    db.commit()
    return {
        "message": "Conversation deleted successfully",
        "conversation_id": conversation_id,
    }
