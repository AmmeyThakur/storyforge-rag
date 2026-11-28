
import json
import re
from pathlib import Path
from threading import Lock
from app.memory_committer import commit_approved_memory
from pydantic import BaseModel, StrictBool

from app.memory_pipeline import prepare_memory_review
from app.character_memory import (
    initialize_database,
    get_characters,
    get_story_memory
)


MANUSCRIPT_DIR = Path("data/manuscripts")
REVIEW_DIR = Path("data/memory_reviews")

extraction_lock = Lock()


def validate_manuscript_id(manuscript_id: str):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", manuscript_id):
        raise ValueError("Invalid manuscript ID.")


def get_manuscript_path(manuscript_id: str) -> Path:
    validate_manuscript_id(manuscript_id)

    path = MANUSCRIPT_DIR / f"{manuscript_id}.txt"

    if not path.is_file():
        raise FileNotFoundError("Manuscript not found.")

    return path


def get_review_path(manuscript_id: str) -> Path:
    validate_manuscript_id(manuscript_id)

    return REVIEW_DIR / f"{manuscript_id}_review.json"


def read_memory_review(manuscript_id: str) -> dict:
    get_manuscript_path(manuscript_id)

    path = get_review_path(manuscript_id)

    if not path.is_file():
        raise FileNotFoundError(
            "No memory review exists for this manuscript."
        )

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def extract_manuscript_memory(manuscript_id: str) -> dict:
    manuscript_path = get_manuscript_path(manuscript_id)

    if not extraction_lock.acquire(blocking=False):
        raise RuntimeError(
            "Another memory extraction is already running."
        )

    try:
        review_path = get_review_path(manuscript_id)

        if review_path.exists():
            return {
                "status": "review_exists",
                "review": read_memory_review(manuscript_id)
            }

        prepare_memory_review(
            manuscript_id=manuscript_id,
            manuscript_path=str(manuscript_path)
        )

        return {
            "status": "extracted",
            "review": read_memory_review(manuscript_id)
        }

    finally:
        extraction_lock.release()


def get_committed_memory(
    manuscript_id: str,
    up_to_chapter: int
) -> dict:

    get_manuscript_path(manuscript_id)

    initialize_database()

    characters = get_characters(manuscript_id)

    memory = get_story_memory(
        manuscript_id=manuscript_id,
        up_to_chapter=up_to_chapter
    )

    return {
        "manuscript_id": manuscript_id,
        "characters": characters,
        "states": memory["states"],
        "relationships": memory["relationships"],
        "events": memory["events"]
    }

class CharacterReview(BaseModel):
    name: str
    backstory: str = ""
    personality: str = ""
    goals: str = ""
    current_state: str = ""
    approved: StrictBool = False


class RelationshipReview(BaseModel):
    character_a: str
    character_b: str
    relationship_type: str
    description: str = ""
    approved: StrictBool = False


class EventReview(BaseModel):
    event_description: str
    characters_involved: list[str]
    approved: StrictBool = False


class ChapterReview(BaseModel):
    chapter_number: int
    characters: list[CharacterReview]
    relationships: list[RelationshipReview]
    events: list[EventReview]


class MemoryReviewRequest(BaseModel):
    manuscript_id: str
    chapters: list[ChapterReview]


def save_and_commit_memory(
    manuscript_id: str,
    review: MemoryReviewRequest
) -> dict:

    get_manuscript_path(manuscript_id)

    if review.manuscript_id != manuscript_id:
        raise ValueError("Manuscript ID mismatch.")

    if not extraction_lock.acquire(blocking=False):
        raise RuntimeError("Another memory operation is running.")

    try:
        original_review = read_memory_review(manuscript_id)

        original_numbers = sorted(
            ch["chapter_number"]
            for ch in original_review["chapters"]
        )

        submitted_numbers = sorted(
            ch.chapter_number for ch in review.chapters
        )

        if original_numbers != submitted_numbers:
            raise ValueError("Invalid review chapter numbers.")

        approved_count = 0

        for chapter in review.chapters:
            for item in chapter.characters:
                if item.approved:
                    if not item.name.strip():
                        raise ValueError(
                            "Approved characters require a name."
                        )
                    approved_count += 1

            for item in chapter.relationships:
                if item.approved:
                    if not all([
                        item.character_a.strip(),
                        item.character_b.strip(),
                        item.relationship_type.strip()
                    ]):
                        raise ValueError(
                            "Approved relationships require valid fields."
                        )
                    approved_count += 1

            for item in chapter.events:
                if item.approved:
                    if not item.event_description.strip():
                        raise ValueError(
                            "Approved events require a description."
                        )
                    approved_count += 1

        if approved_count == 0:
            raise ValueError(
                "Approve at least one record before saving."
            )

        review_path = get_review_path(manuscript_id)

        temporary_path = review_path.with_suffix(".tmp")

        try:
            temporary_path.write_text(
                json.dumps(
                    review.model_dump(),
                    indent=2,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            counts = commit_approved_memory(
                str(temporary_path)
            )

            temporary_path.replace(review_path)

        finally:
            temporary_path.unlink(missing_ok=True)

        return {
            "status": "committed",
            "manuscript_id": manuscript_id,
            "approved_count": approved_count,
            "counts": counts
        }

    finally:
        extraction_lock.release()
