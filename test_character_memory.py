
from app.character_memory import (
    initialize_database,
    save_character_state,
    save_relationship,
    save_story_event,
    get_story_memory
)

initialize_database()

save_character_state(
    "sample_story", "Alex", 1,
    "Brave but distrustful",
    "Discover what happened to his father",
    "Trusts Sarah despite his general suspicion"
)

save_character_state(
    "sample_story", "Alex", 3,
    "Brave, suspicious, emotionally conflicted",
    "Discover the truth about Sarah",
    "Found evidence of Sarah's secret alliance"
)

save_relationship(
    "sample_story", "Alex", "Sarah",
    "Close friends",
    "Alex considers Sarah his most trusted friend",
    1
)

save_relationship(
    "sample_story", "Alex", "Sarah",
    "Strained friendship",
    "Alex discovers evidence of Sarah's betrayal",
    3
)

save_story_event(
    "sample_story", 3,
    "Alex discovers a letter connecting Sarah to Lord Varyn",
    "Alex, Sarah, Lord Varyn"
)

memory = get_story_memory(
    manuscript_id="sample_story",
    up_to_chapter=3
)

print("\nCHARACTER STATES:")
for state in memory["states"]:
    print(state)

print("\nRELATIONSHIPS:")
for relationship in memory["relationships"]:
    print(relationship)

print("\nSTORY EVENTS:")
for event in memory["events"]:
    print(event)
