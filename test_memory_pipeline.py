
from app.memory_pipeline import prepare_memory_review


def main():
    review_file = prepare_memory_review(
        manuscript_id="sample_story",
        manuscript_path="data/manuscripts/sample_story.txt"
    )

    print("\nExtraction completed successfully.")
    print(f"Review the results in: {review_file}")


if __name__ == "__main__":
    main()
