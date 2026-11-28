
import json
from pathlib import Path

from app.document_loader import load_manuscript
from app.text_chunker import split_into_chapters
from app.character_extractor import extract_characters
from app.story_extractor import extract_story_information


REVIEW_DIR = Path("data/memory_reviews")


def prepare_memory_review(
    manuscript_id: str,
    manuscript_path: str
) -> Path:

    manuscript = load_manuscript(manuscript_path)
    chapters = split_into_chapters(manuscript)

    review_data = {
        "manuscript_id": manuscript_id,
        "chapters": []
    }

    for chapter in chapters:
        chapter_number = chapter["chapter_number"]

        print(
            f"\nProcessing Chapter {chapter_number}...",
            flush=True
        )

        characters = extract_characters(chapter["text"])

        story_information = extract_story_information(
            chapter["text"]
        )

        review_data["chapters"].append({
            "chapter_number": chapter_number,
            "characters": [
                {
                    **character,
                    "approved": False
                }
                for character in characters
            ],
            "events": [
                {
                    **event,
                    "approved": False
                }
                for event in story_information["events"]
            ],
            "relationships": [
                {
                    **relationship,
                    "approved": False
                }
                for relationship in story_information["relationships"]
            ]
        })

    REVIEW_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = REVIEW_DIR / f"{manuscript_id}_review.json"

    if output_path.exists():
        raise FileExistsError(
            f"Review already exists: {output_path}. "
            "Rename or archive it before generating another."
        )

    output_path.write_text(
        json.dumps(
            review_data,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print(f"\nReview file created: {output_path}")

    return output_path
