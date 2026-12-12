
from backend.memory.memory_extractor import MemoryExtractor


def main():

    extractor = MemoryExtractor()

    test_message = """
    I want to become an AI engineer.
    I am learning Python, LangGraph and RAG.
    My goal is to complete my LIFEOS AI project
    before my graduation in May 2027.
    """

    memories = extractor.extract(test_message)

    print("\nLIFEOS MEMORY EXTRACTION TEST")
    print("=" * 45)

    for index, memory in enumerate(memories, start=1):
        print(f"\nMemory {index}")
        print("Category:", memory["category"])
        print("Content:", memory["content"])
        print("Importance:", memory["importance"])
        print("Confidence:", memory["confidence"])

    print("\nTotal memories extracted:", len(memories))


if __name__ == "__main__":
    main()
