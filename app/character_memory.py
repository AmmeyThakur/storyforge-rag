
import sqlite3
from pathlib import Path

DB_PATH = Path("data/storyforge.db")


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn



def initialize_database():
    conn = get_connection()

    try:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS characters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manuscript_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    backstory TEXT NOT NULL,
                    personality TEXT NOT NULL,
                    goals TEXT NOT NULL,
                    current_state TEXT NOT NULL,
                    last_updated_chapter INTEGER NOT NULL DEFAULT 0,
                    UNIQUE(manuscript_id, name)
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS character_states (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manuscript_id TEXT NOT NULL,
                    character_name TEXT NOT NULL,
                    chapter_number INTEGER NOT NULL,
                    personality TEXT NOT NULL,
                    goals TEXT NOT NULL,
                    current_state TEXT NOT NULL,
                    UNIQUE(
                        manuscript_id,
                        character_name,
                        chapter_number
                    )
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS character_relationships (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manuscript_id TEXT NOT NULL,
                    character_a TEXT NOT NULL,
                    character_b TEXT NOT NULL,
                    relationship_type TEXT NOT NULL,
                    description TEXT NOT NULL,
                    chapter_number INTEGER NOT NULL,
                    UNIQUE(
                        manuscript_id,
                        character_a,
                        character_b,
                        chapter_number
                    )
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS story_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manuscript_id TEXT NOT NULL,
                    chapter_number INTEGER NOT NULL,
                    event_description TEXT NOT NULL,
                    characters_involved TEXT NOT NULL
                )
            """)

    finally:
        conn.close()




def save_character(
    manuscript_id: str,
    name: str,
    backstory: str,
    personality: str,
    goals: str,
    current_state: str,
    last_updated_chapter: int = 0
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO characters (
                manuscript_id, name, backstory,
                personality, goals, current_state,
                last_updated_chapter
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(manuscript_id, name)
            DO UPDATE SET
                backstory = excluded.backstory,
                personality = excluded.personality,
                goals = excluded.goals,
                current_state = excluded.current_state,
                last_updated_chapter =
                    excluded.last_updated_chapter
        """, (
            manuscript_id, name, backstory,
            personality, goals, current_state,
            last_updated_chapter
        ))


def get_characters(manuscript_id: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM characters
            WHERE manuscript_id = ?
            ORDER BY name
        """, (manuscript_id,)).fetchall()

    return [dict(row) for row in rows]

def save_character_state(
    manuscript_id, character_name, chapter_number,
    personality, goals, current_state
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO character_states
            (manuscript_id, character_name, chapter_number,
             personality, goals, current_state)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(manuscript_id, character_name, chapter_number)
            DO UPDATE SET
                personality = excluded.personality,
                goals = excluded.goals,
                current_state = excluded.current_state
        """, (
            manuscript_id, character_name, chapter_number,
            personality, goals, current_state
        ))


def save_relationship(
    manuscript_id, character_a, character_b,
    relationship_type, description, chapter_number
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO character_relationships
            (manuscript_id, character_a, character_b,
             relationship_type, description, chapter_number)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(
                manuscript_id, character_a,
                character_b, chapter_number
            )
            DO UPDATE SET
                relationship_type = excluded.relationship_type,
                description = excluded.description
        """, (
            manuscript_id, character_a, character_b,
            relationship_type, description, chapter_number
        ))


def save_story_event(
    manuscript_id, chapter_number,
    event_description, characters_involved
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO story_events
            (manuscript_id, chapter_number,
             event_description, characters_involved)
            VALUES (?, ?, ?, ?)
        """, (
            manuscript_id, chapter_number,
            event_description, characters_involved
        ))


def get_story_memory(manuscript_id, up_to_chapter):
    with get_connection() as conn:
        states = conn.execute("""
            SELECT * FROM character_states
            WHERE manuscript_id = ?
              AND chapter_number <= ?
            ORDER BY chapter_number
        """, (manuscript_id, up_to_chapter)).fetchall()

        relationships = conn.execute("""
            SELECT * FROM character_relationships
            WHERE manuscript_id = ?
              AND chapter_number <= ?
            ORDER BY chapter_number
        """, (manuscript_id, up_to_chapter)).fetchall()

        events = conn.execute("""
            SELECT * FROM story_events
            WHERE manuscript_id = ?
              AND chapter_number <= ?
            ORDER BY chapter_number
        """, (manuscript_id, up_to_chapter)).fetchall()

    return {
        "states": [dict(row) for row in states],
        "relationships": [dict(row) for row in relationships],
        "events": [dict(row) for row in events]
    }

