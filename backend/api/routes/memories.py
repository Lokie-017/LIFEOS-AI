from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import PersonalMemory
from backend.schemas import MemoryUpdate


router = APIRouter()
ALLOWED_CATEGORIES = {
    "personal_fact", "career_goal", "learning_goal", "project_goal",
    "preference", "skill", "commitment", "constraint", "experience", "other",
}


@router.get("/api/memories")
def list_memories(db: Session = Depends(get_db)):
    memories = db.query(PersonalMemory).order_by(PersonalMemory.updated_at.desc()).all()
    return [
        {
            "id": memory.id,
            "category": memory.category,
            "content": memory.content,
            "importance": memory.importance,
            "confidence": memory.confidence,
            "source_conversation_id": memory.source_conversation_id,
            "created_at": memory.created_at,
            "updated_at": memory.updated_at,
        }
        for memory in memories
    ]


@router.patch("/api/memories/{memory_id}")
def update_memory(memory_id: int, data: MemoryUpdate, db: Session = Depends(get_db)):
    memory = db.query(PersonalMemory).filter(PersonalMemory.id == memory_id).first()
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")

    updates = data.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No update fields provided")
    if "content" in updates:
        if not updates["content"] or not updates["content"].strip():
            raise HTTPException(status_code=400, detail="Memory content cannot be empty")
        updates["content"] = updates["content"].strip()
    if "category" in updates and updates["category"] not in ALLOWED_CATEGORIES:
        raise HTTPException(status_code=400, detail="Invalid memory category")

    for field, value in updates.items():
        setattr(memory, field, value)
    db.commit()
    db.refresh(memory)
    return {
        "message": "Memory updated successfully",
        "id": memory.id,
        "category": memory.category,
        "content": memory.content,
        "importance": memory.importance,
        "confidence": memory.confidence,
    }


@router.delete("/api/memories/{memory_id}")
def delete_memory(memory_id: int, db: Session = Depends(get_db)):
    memory = db.query(PersonalMemory).filter(PersonalMemory.id == memory_id).first()
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    db.delete(memory)
    db.commit()
    return {"message": "Memory deleted successfully", "memory_id": memory_id}
