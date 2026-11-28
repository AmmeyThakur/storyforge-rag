
import json

from app.document_loader import load_manuscript
from app.text_chunker import split_into_chapters
from app.character_extractor import extract_characters


def main():
    manuscript = load_manuscript(
        "data/manuscripts/sample_story.txt"
    )

    chapters = split_into_chapters(manuscript)

    for chapter in chapters:
        if chapter["chapter_number"] != 3:
            continue
        chapter_number = chapter["chapter_number"]

        print(f"\nExtracting Chapter {chapter_number}...")
        print(
    f"Chapter {chapter_number} "
    f"contains {len(chapter['text'])} characters."
)

        print(
            "Preview:",
            repr(chapter["text"][:200])
        )

        characters = extract_characters(
            chapter["text"]
        )

        print(json.dumps(
            characters,
            indent=2,
            ensure_ascii=False
        ))


if __name__ == "__main__":
    main()
