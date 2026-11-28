
from app.character_memory import (
    initialize_database,
    save_character,
    get_characters
)

initialize_database()

save_character(
    manuscript_id="sample_story",
    name="Alex",
    backstory=(
        "Alex grew up in Eldoria. His father disappeared "
        "when he was ten years old."
    ),
    personality="Brave, loyal, distrustful of others.",
    goals="Discover what happened to his father.",
    current_state=(
        "Discovered a letter connecting Sarah to Lord "
        "Varyn. He feels betrayed but has not confronted her."
    ),
    last_updated_chapter=3
)

save_character(
    manuscript_id="sample_story",
    name="Sarah",
    backstory=(
        "Sarah is Alex's childhood friend. She secretly "
        "formed an alliance with Lord Varyn."
    ),
    personality="Intelligent, brave, protective.",
    goals="Protect Alex from a greater threat.",
    current_state=(
        "Alex has discovered evidence of her secret "
        "alliance, but she has not yet explained herself."
    ),
    last_updated_chapter=3
)

characters = get_characters("sample_story")

for character in characters:
    print(f"\nCharacter: {character['name']}")
    print(f"Personality: {character['personality']}")
    print(f"Goals: {character['goals']}")
    print(f"Current State: {character['current_state']}")
