
import json
import sqlite3
from pathlib import Path

from app.character_memory import get_connection, initialize_database


def commit_approved_memory(review_path: str) -> dict:
    path = Path(review_path)

    if not path.is_file():
        raise FileNotFoundError(f"Review file not found: {path}")

    review = json.loads(path.read_text(encoding="utf-8"))
    manuscript_id = review["manuscript_id"]

    if not isinstance(manuscript_id, str) or not manuscript_id.strip():
        raise ValueError("Invalid manuscript ID.")

    chapters = review["chapters"]

    # Validate all records before writing to SQLite.
    for chapter in chapters:
        number = chapter["chapter_number"]

        if type(number) is not int or number < 1:
            raise ValueError("Invalid chapter number.")

        for category in ("characters", "events", "relationships"):
            for item in chapter.get(category, []):
                if type(item.get("approved")) is not bool:
                    raise ValueError(
                        f"Missing boolean approved field in {category}."
                    )

                if not item["approved"]:
                    continue

                required = {
                    "characters": ["name"],
                    "events": ["event_description"],
                    "relationships": [
                        "character_a",
                        "character_b",
                        "relationship_type"
                    ]
                }[category]

                for field in required:
                    value = item.get(field)
                    if not isinstance(value, str) or not value.strip():
                        raise ValueError(
                            f"Invalid {field} in Chapter {number}."
                        )

    initialize_database()
    conn = get_connection()

    counts = {
        "characters": 0,
        "states": 0,
        "events": 0,
        "relationships": 0
    }

    try:
        with conn:
            for chapter in sorted(
                chapters,
                key=lambda c: c["chapter_number"]
            ):
                number = chapter["chapter_number"]

                # 1. Approved character profiles and states
                for character in chapter.get("characters", []):
                    if not character["approved"]:
                        continue

                    name = character["name"].strip()
                    backstory = character.get("backstory", "") or ""
                    personality = character.get("personality", "") or ""
                    goals = character.get("goals", "") or ""
                    current_state = character.get("current_state", "") or ""

                    conn.execute("""
                        INSERT INTO characters (
                            manuscript_id, name, backstory,
                            personality, goals, current_state,
                            last_updated_chapter
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(manuscript_id, name)
                        DO UPDATE SET
                            backstory = COALESCE(
                                NULLIF(excluded.backstory, ''),
                                characters.backstory
                            ),
                            personality = COALESCE(
                                NULLIF(excluded.personality, ''),
                                characters.personality
                            ),
                            goals = COALESCE(
                                NULLIF(excluded.goals, ''),
                                characters.goals
                            ),
                            current_state = COALESCE(
                                NULLIF(excluded.current_state, ''),
                                characters.current_state
                            ),
                            last_updated_chapter = MAX(
                                characters.last_updated_chapter,
                                excluded.last_updated_chapter
                            )
                    """, (
                        manuscript_id, name, backstory,
                        personality, goals, current_state, number
                    ))

                    counts["characters"] += 1

                    conn.execute("""
                        INSERT INTO character_states (
                            manuscript_id, character_name,
                            chapter_number, personality,
                            goals, current_state
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(
                            manuscript_id,
                            character_name,
                            chapter_number
                        )
                        DO UPDATE SET
                            personality = excluded.personality,
                            goals = excluded.goals,
                            current_state = excluded.current_state
                    """, (
                        manuscript_id, name, number,
                        personality, goals, current_state
                    ))

                    counts["states"] += 1

                # 2. Approved relationships
                for relationship in chapter.get("relationships", []):
                    if not relationship["approved"]:
                        continue

                    conn.execute("""
                        INSERT INTO character_relationships (
                            manuscript_id, character_a,
                            character_b, relationship_type,
                            description, chapter_number
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(
                            manuscript_id,
                            character_a,
                            character_b,
                            chapter_number
                        )
                        DO UPDATE SET
                            relationship_type = excluded.relationship_type,
                            description = excluded.description
                    """, (
                        manuscript_id,
                        relationship["character_a"].strip(),
                        relationship["character_b"].strip(),
                        relationship["relationship_type"].strip(),
                        relationship.get("description", "") or "",
                        number
                    ))

                    counts["relationships"] += 1

                # 3. Approved story events
                for event in chapter.get("events", []):
                    if not event["approved"]:
                        continue

                    description = event["event_description"].strip()
                    involved = event.get("characters_involved", [])

                    if not isinstance(involved, list) or not all(
                        isinstance(name, str) for name in involved
                    ):
                        raise ValueError("Invalid characters_involved.")

                    existing = conn.execute("""
                        SELECT id FROM story_events
                        WHERE manuscript_id = ?
                          AND chapter_number = ?
                          AND event_description = ?
                    """, (
                        manuscript_id, number, description
                    )).fetchone()

                    if existing:
                        continue

                    conn.execute("""
                        INSERT INTO story_events (
                            manuscript_id, chapter_number,
                            event_description, characters_involved
                        )
                        VALUES (?, ?, ?, ?)
                    """, (
                        manuscript_id,
                        number,
                        description,
                        ", ".join(involved)
                    ))

                    counts["events"] += 1

    finally:
        conn.close()

    return counts
