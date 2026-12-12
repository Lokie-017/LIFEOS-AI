
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base
from backend import models
from backend.memory.memory_retriever import MemoryRetriever


def main():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    TestSession = sessionmaker(bind=engine)
    db = TestSession()

    try:

        db.add_all([
            models.PersonalMemory(
                category="career_goal",
                content="Wants to become an AI engineer",
                importance=5,
                confidence=100
            ),
            models.PersonalMemory(
                category="learning_goal",
                content="Learning Python, LangGraph and RAG",
                importance=4,
                confidence=95
            ),
            models.PersonalMemory(
                category="preference",
                content="Prefers practical project-based learning",
                importance=3,
                confidence=90
            )
        ])

        db.commit()

        retriever = MemoryRetriever()

        results = retriever.retrieve(
            db=db,
            query="What is my career goal?",
            limit=15
        )

        print("\nLIFEOS MEMORY RETRIEVAL TEST")
        print("=" * 40)

        for memory in results:
            print(memory.category, "-", memory.content)

        assert len(results) == 3
        assert results[0].category == "career_goal"

        print("\nMEMORY RETRIEVAL TEST PASSED")

    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


if __name__ == "__main__":
    main()
