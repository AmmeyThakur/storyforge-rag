
import json

from app.document_loader import load_manuscript
from app.text_chunker import split_into_chapters
from app.story_extractor import extract_story_information


def main():
    manuscript = load_manuscript(
        "data/manuscripts/sample_story.txt"
    )

    chapters = split_into_chapters(manuscript)

    for chapter in chapters:
        chapter_number = chapter["chapter_number"]

        print(f"\nExtracting Chapter {chapter_number}...")

        result = extract_story_information(
            chapter["text"]
        )

        print(json.dumps(
            result,
            indent=2,
            ensure_ascii=False
        ))


if __name__ == "__main__":
    main()
