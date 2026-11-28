
from app.retriever import retrieve_context
from app.llm import generate_response

from app.character_memory import get_story_memory

def generate_chapter(
    manuscript_id: str,
    chapter_number: int,
    chapter_instructions: str,
    top_k: int = 5
) -> dict:

    if not chapter_instructions.strip():
        raise ValueError("Chapter instructions cannot be empty.")

    # Step 1: Retrieve relevant story passages
    retrieved_chunks = retrieve_context(
        query=chapter_instructions,
        manuscript_id=manuscript_id,
        top_k=top_k,
        up_to_chapter=chapter_number - 1
    )

    if not retrieved_chunks:
        raise ValueError(
            "No manuscript context found. "
            "Please ingest a manuscript first."
        )
    
    # Retrieve structured character memory

    
    # For this test, we are generating Chapter 4.
    # Therefore, retrieve memory only through Chapter 3.
    if chapter_number < 1:
        raise ValueError("Chapter number must be positive.")

    previous_chapter = chapter_number - 1

    story_memory = get_story_memory(
        manuscript_id=manuscript_id,
        up_to_chapter=previous_chapter
    )
    # NEW: Find the latest valid state for each character
    latest_states = {}

    for state in story_memory["states"]:
        name = state["character_name"]

        if (
            name not in latest_states
            or state["chapter_number"]
            > latest_states[name]["chapter_number"]
        ):
            latest_states[name] = state

    # NEW: Build character context from historical states
    character_context = "\n\n".join(
        (
            f"Character: {s['character_name']}\n"
            f"Personality: {s['personality']}\n"
            f"Goals: {s['goals']}\n"
            f"Current State: {s['current_state']}"
        )
        for s in latest_states.values()
    )

    # Existing code: Build historical context
    historical_context = "\n\n".join(
        [
            f"Chapter {s['chapter_number']} - "
            f"{s['character_name']}: {s['current_state']}"
            for s in story_memory["states"]
        ]
        +
        [
            f"Chapter {r['chapter_number']} - "
            f"{r['character_a']} and {r['character_b']}: "
            f"{r['relationship_type']} - {r['description']}"
            for r in story_memory["relationships"]
        ]
        +
        [
            f"Chapter {e['chapter_number']} - "
            f"Event: {e['event_description']}"
            for e in story_memory["events"]
        ]
    )


    historical_context = "\n\n".join(
        [
            f"Chapter {s['chapter_number']} - "
            f"{s['character_name']}: {s['current_state']}"
            for s in story_memory["states"]
        ]
        +
        [
            f"Chapter {r['chapter_number']} - "
            f"{r['character_a']} and {r['character_b']}: "
            f"{r['relationship_type']} - {r['description']}"
            for r in story_memory["relationships"]
        ]
        +
        [
            f"Chapter {e['chapter_number']} - "
            f"Event: {e['event_description']}"
            for e in story_memory["events"]
        ]
    )



    # Step 2: Combine retrieved passages
    context = "\n\n".join(
        f"[Source {i + 1}]\n{chunk['text']}"
        for i, chunk in enumerate(retrieved_chunks)
    )

    # Step 3: Construct the augmented prompt

    prompt = f"""
    You are a creative writing assistant.

    Your task is to generate the next chapter of a novel
    while maintaining character and story consistency.

    CHARACTER MEMORY:
    {character_context}

    HISTORICAL STORY MEMORY:
    {historical_context}

    RETRIEVED STORY CONTEXT:
    {context}

    AUTHOR'S INSTRUCTIONS:
    {chapter_instructions}

    RULES:
    1. Respect established character backstories.
    2. Preserve character personalities and motivations.
    3. Consider how characters have evolved over time.
    4. Maintain consistency with previous story events.
    5. Respect established character relationships.
    6. Do not contradict previously established facts.
    7. Write natural dialogue and engaging descriptions.
    8. Avoid introducing unexplained changes in character behavior.

    Generate a coherent new chapter draft.
    """

    # Step 4: Generate chapter using Ollama
    generated_chapter = generate_response(prompt)

    return {
        "manuscript_id": manuscript_id,
        "instructions": chapter_instructions,
        "retrieved_context": retrieved_chunks,
        "generated_chapter": generated_chapter
    }