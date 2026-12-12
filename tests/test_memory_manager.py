
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base
from backend import models
from backend.memory.memory_manager import MemoryManager


def main():

    # Use a separate in-memory database for testing.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    TestSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    db = TestSession()

    try:

        manager = MemoryManager()

        test_memories = [
            {
                "category": "career_goal",
                "content": "Wants to become an AI engineer",
                "importance": 5,
                "confidence": 100
            },
            {
                "category": "learning_goal",
                "content": "Learning Python and LangGraph",
                "importance": 4,
                "confidence": 95
            }
        ]

        first_save = manager.save_memories(
            db,
            test_memories
        )

        print("First save:", len(first_save))

        # Save the same memories again.
        second_save = manager.save_memories(
            db,
            test_memories
        )

        print("Second save:", len(second_save))

        total = db.query(models.PersonalMemory).count()

        print("Total database memories:", total)

        for memory in db.query(models.PersonalMemory).all():
            print(
                memory.id,
                memory.category,
                memory.content
            )

        assert total == 2, "Duplicate memories were created!"

        print("\nMEMORY STORAGE TEST PASSED")

    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


if __name__ == "__main__":
    main()
