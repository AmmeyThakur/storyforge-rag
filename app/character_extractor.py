
import json
from ollama import Client

from ollama import chat
from pydantic import BaseModel, Field


MODEL_NAME = "qwen3:1.7b"


class CharacterFact(BaseModel):
    name: str
    backstory: str = ""
    personality: str = ""
    goals: str = ""
    current_state: str = ""


class ChapterExtraction(BaseModel):
    characters: list[CharacterFact] = Field(
        default_factory=list
    )

client = Client(
        host="http://localhost:11434",
        timeout=120
    )
def extract_characters(chapter_text: str) -> list[dict]:
    if not chapter_text.strip():
        raise ValueError("Chapter text cannot be empty.")


    prompt = f"""
    You are a character information extraction system.

    Analyze the chapter and identify every named character
    mentioned, including characters who do not appear directly.

    For each character, extract:

    1. name:
    The character's name.

    2. backstory:
    Facts about their past, family, childhood,
    or events that happened before the current story.

    3. personality:
    Stable personality traits such as brave, cautious,
    distrustful, loyal, or ambitious.
    Do NOT put actions or relationships here.

    4. goals:
    What the character wants to achieve.
    Include only explicitly stated goals.

    5. current_state:
    The character's situation, emotions, knowledge,
    or important actions at the end of this chapter.

    IMPORTANT RULES:
    - Extract characters even if they appear only briefly.
    - Do not invent information.
    - Do not confuse actions with personality traits.
    - Do not confuse relationships with personality traits.
    - If a field is unknown, return an empty string.
    - If a character is mentioned, include them even if
    only their name is known.
    - Return valid structured data matching the schema.
    - Do not return an empty character list when the
    chapter contains named characters.

    EXAMPLE:

    Text:
    "Alex discovered Sarah's secret letter.
    He felt betrayed and decided to confront her."

    Expected:
    {{
    "characters": [
        {{
        "name": "Alex",
        "backstory": "",
        "personality": "",
        "goals": "Confront Sarah",
        "current_state": "Discovered Sarah's letter and feels betrayed"
        }},
        {{
        "name": "Sarah",
        "backstory": "",
        "personality": "",
        "goals": "",
        "current_state": "Her secret letter has been discovered by Alex"
        }}
    ]
    }}

    CHAPTER TO ANALYZE:
    {chapter_text}
    """




    print("Sending chapter to Ollama...", flush=True)

    response = client.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        format=ChapterExtraction.model_json_schema(),
        think=False,
        options={
            "temperature": 0,
            "num_predict": 400,
            "num_ctx": 2048
        }
    )

    print("Ollama response received!", flush=True)

    result = ChapterExtraction.model_validate_json(
        response.message.content or "{}"
    )

    return [
        character.model_dump()
        for character in result.characters
    ]
