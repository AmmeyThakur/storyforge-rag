
from ollama import chat

MODEL_NAME = "qwen3:1.7b"


def generate_response(prompt: str) -> str:
    response = chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a creative writing assistant. "
                    "Help authors develop stories while maintaining "
                    "character consistency and narrative coherence."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response.message.content or ""
