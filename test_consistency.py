
import json

from app.consistency_checker import check_chapter_consistency


def main():

    test_chapter = """
    Chapter 4: The Revelation

    Alex stood in the castle courtyard.

    He remembered his father disappearing
    when he was only five years old.

    Sarah approached him quietly.

    Alex looked at her and remembered
    discovering the secret letter.

    He still felt betrayed.
    """

    report = check_chapter_consistency(
        manuscript_id="sample_story",
        chapter_number=4,
        generated_chapter=test_chapter
    )

    print("\nCONSISTENCY REPORT:")
    print(json.dumps(
        report,
        indent=2,
        ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
