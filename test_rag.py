
from app.rag_pipeline import generate_chapter

def main():
    print("Starting StoryForge RAG test...\n")

    result = generate_chapter(
        manuscript_id="sample_story",
        chapter_number=4,
        chapter_instructions=(
            "Write Chapter 4. Alex confronts Sarah "
            "about the letter from Lord Varyn. "
            "Maintain Alex's distrustful personality "
            "and end with a cliffhanger."
        ),
        top_k=5
    )


    print("RETRIEVED CONTEXT:\n")

    for chunk in result["retrieved_context"]:
        print(chunk["text"])
        print("-" * 50)

    print("\nGENERATED CHAPTER:\n")
    print(result["generated_chapter"])

if __name__ == "__main__":
    main()