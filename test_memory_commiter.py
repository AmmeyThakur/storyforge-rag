
from app.memory_committer import commit_approved_memory
from app.character_memory import get_story_memory, get_characters


def main():
    manuscript_id = "sample_story"

    result = commit_approved_memory(
        "data/memory_reviews/sample_story_review.json"
    )

    print("\nMemory import completed:")
    print(result)

    print("\nSaved character profiles:")
    for character in get_characters(manuscript_id):
        print(character)

    print("\nHistorical memory through Chapter 3:")
    memory = get_story_memory(
        manuscript_id=manuscript_id,
        up_to_chapter=3
    )

    for category, records in memory.items():
        print(f"\n{category.upper()}")
        for record in records:
            print(record)


if __name__ == "__main__":
    main()
