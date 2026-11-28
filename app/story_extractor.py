
from ollama import Client
from pydantic import BaseModel, Field


MODEL_NAME = "qwen3:1.7b"

client = Client(
    host="http://localhost:11434",
    timeout=120
)


class StoryEvent(BaseModel):
    event_description: str
    characters_involved: list[str] = Field(
        default_factory=list
    )


class CharacterRelationship(BaseModel):
    character_a: str
    character_b: str
    relationship_type: str
    description: str


class StoryExtraction(BaseModel):
    events: list[StoryEvent] = Field(
        default_factory=list
    )

    relationships: list[CharacterRelationship] = Field(
        default_factory=list
    )


def extract_story_information(chapter_text: str) -> dict:
    if not chapter_text.strip():
        raise ValueError("Chapter text cannot be empty.")

    prompt = f"""
You extract story events and character relationships.

Extract only information directly supported by the text.

EVENTS:
- Identify important actions, discoveries, decisions,
  revelations, or changes in the story.
- Write each event as one concise factual sentence.
- Include the names of involved characters.

RELATIONSHIPS:
- Identify relationships explicitly established or changed.
- Examples: friends, enemies, allies, family, strained trust.
- Do not invent relationships.
- Do not infer motivations unless stated.
- If no relationship is established, return an empty list.

IMPORTANT:
- Never invent character traits, goals, or events.
- Return structured data matching the schema.
- Use empty lists when information is unavailable.

CHAPTER:
{chapter_text}
"""

    print("Extracting story events and relationships...",
          flush=True)

    response = client.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        format=StoryExtraction.model_json_schema(),
        think=False,
        options={
            "temperature": 0,
            "num_predict": 500,
            "num_ctx": 2048
        }
    )

    result = StoryExtraction.model_validate_json(
        response.message.content or "{}"
    )

    return result.model_dump()
