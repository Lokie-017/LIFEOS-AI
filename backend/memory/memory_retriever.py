
from sqlalchemy.orm import Session

from backend.models import PersonalMemory


class MemoryRetriever:

    def retrieve(
        self,
        db: Session,
        query: str,
        limit: int = 15
    ) -> list[PersonalMemory]:

        memories = (
            db.query(PersonalMemory)
            .order_by(
                PersonalMemory.importance.desc(),
                PersonalMemory.updated_at.desc()
            )
            .all()
        )

        if not memories:
            return []

        query_words = {
            word.lower().strip(".,!?;:()[]{}\"'")
            for word in query.split()
            if len(word) > 2
        }

        ranked = []

        for memory in memories:

            content_words = {
                word.lower().strip(".,!?;:()[]{}\"'")
                for word in memory.content.split()
                if len(word) > 2
            }

            overlap = len(query_words.intersection(content_words))

            score = (
                overlap * 3
                + (memory.importance or 1)
                + (memory.confidence or 0) / 100
            )

            ranked.append((score, memory))

        ranked.sort(
            key=lambda item: item[0],
            reverse=True
        )

        return [
            memory
            for _, memory in ranked[:limit]
        ]
