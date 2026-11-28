
from ollama import Client
from pydantic import BaseModel, Field
from app.retriever import retrieve_context

from app.character_memory import get_story_memory


MODEL_NAME = "qwen3:1.7b"

client = Client(
    host="http://localhost:11434",
    timeout=180
)


class Contradiction(BaseModel):
    category: str
    description: str
    historical_evidence: str
    draft_evidence: str
    suggested_fix: str


class ConsistencyReport(BaseModel):
    contradictions: list[Contradiction] = Field(
        default_factory=list
    )


def check_chapter_consistency(
    manuscript_id: str,
    chapter_number: int,
    generated_chapter: str
) -> dict:

    if chapter_number < 1:
        raise ValueError("Invalid chapter number.")

    if not generated_chapter.strip():
        raise ValueError("Generated chapter is empty.")

    memory = get_story_memory(
        manuscript_id=manuscript_id,
        up_to_chapter=chapter_number - 1
    )

    historical_facts = []

    for state in memory["states"]:
        historical_facts.append(
            f"Chapter {state['chapter_number']} | "
            f"Character {state['character_name']} | "
            f"Personality: {state['personality']} | "
            f"Goals: {state['goals']} | "
            f"State: {state['current_state']}"
        )

    for relationship in memory["relationships"]:
        historical_facts.append(
            f"Chapter {relationship['chapter_number']} | "
            f"Relationship: "
            f"{relationship['character_a']} and "
            f"{relationship['character_b']} | "
            f"{relationship['relationship_type']} | "
            f"{relationship['description']}"
        )

    for event in memory["events"]:
        historical_facts.append(
            f"Chapter {event['chapter_number']} | "
            f"Event: {event['event_description']}"
        )

    if not historical_facts:
        return {
            "status": "insufficient_memory",
            "contradictions": []
        }

    
    # Retrieve relevant manuscript passages from earlier chapters.
    # Use a bounded query to keep local inference manageable.
    retrieved_chunks = retrieve_context(
        query=generated_chapter[:1500],
        manuscript_id=manuscript_id,
        top_k=5,
        up_to_chapter=chapter_number - 1
    )

    manuscript_evidence = []

    for chunk in retrieved_chunks:
        metadata = chunk.get("metadata") or {}
        source_chapter = metadata.get("chapter_number")

        # Defense against accidental future-chapter leakage
        if (
            not isinstance(source_chapter, int)
            or source_chapter >= chapter_number
        ):
            continue

        manuscript_evidence.append(
            f"Original Chapter {source_chapter}:\n"
            f"{chunk['text']}"
        )

    historical_context = "\n".join(historical_facts)

    original_passages = "\n\n".join(
        manuscript_evidence
    )



    
    prompt = f"""
    You are a careful story continuity checker.

    Your job is to identify factual contradictions between
    a newly drafted chapter and previously established story facts.

    Use two evidence sources:

    1. APPROVED HISTORICAL MEMORY
    Character states, relationships, and past events.

    2. ORIGINAL MANUSCRIPT PASSAGES
    Relevant excerpts from previously written chapters.

    Rules:
    - Only flag clear contradictions supported by evidence.
    - Do not invent facts or evidence.
    - Character development is not automatically a contradiction.
    - A new revelation is not automatically a contradiction.
    - Do not treat missing information as a contradiction.
    - Historical evidence must be quoted or accurately referenced.
    - Draft evidence must come from the draft.
    - Do not rewrite the chapter.
    - If there are no clear contradictions, return an empty list.
    - Return structured data matching the schema.

    APPROVED HISTORICAL MEMORY:
    {historical_context}

    ORIGINAL MANUSCRIPT PASSAGES:
    {original_passages}

    DRAFT CHAPTER:
    {generated_chapter}
    """


    print("Checking chapter consistency...", flush=True)

    response = client.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        format=ConsistencyReport.model_json_schema(),
        think=False,
        options={
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 800
        }
    )

    report = ConsistencyReport.model_validate_json(
        response.message.content or "{}"
    )

    return {
        "status": "reviewed",
        "contradictions": [
            issue.model_dump()
            for issue in report.contradictions
        ]
    }
