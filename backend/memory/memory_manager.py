
from sqlalchemy.orm import Session

from backend.models import PersonalMemory


class MemoryManager:
    """
    Stores extracted memories and avoids exact duplicates.
    """

    def save_memories(
        self,
        db: Session,
        memories: list,
        conversation_id: int | None = None
    ) -> list:

        saved_memories = []

        for item in memories:

            category = item["category"]
            content = item["content"].strip()

            if not content:
                continue

            # Find an existing memory with the same category
            # and exact text (case-insensitive).
            existing = (
                db.query(PersonalMemory)
                .filter(
                    PersonalMemory.category == category
                )
                .all()
            )

            existing_memory = next(
                (
                    memory for memory in existing
                    if memory.content.strip().casefold()
                    == content.casefold()
                ),
                None
            )

            if existing_memory:

                # Keep the stronger importance/confidence values.
                existing_memory.importance = max(
                    existing_memory.importance or 1,
                    item["importance"]
                )

                existing_memory.confidence = max(
                    existing_memory.confidence or 0,
                    item["confidence"]
                )

                if conversation_id is not None:
                    existing_memory.source_conversation_id = conversation_id

                saved_memories.append(existing_memory)

            else:

                new_memory = PersonalMemory(
                    category=category,
                    content=content,
                    importance=item["importance"],
                    confidence=item["confidence"],
                    source_conversation_id=conversation_id
                )

                db.add(new_memory)
                saved_memories.append(new_memory)

        try:
            db.commit()

            for memory in saved_memories:
                db.refresh(memory)

        except Exception:
            db.rollback()
            raise

        return saved_memories
