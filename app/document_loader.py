
from pathlib import Path


def load_manuscript(file_path: str) -> str:
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Manuscript not found: {file_path}"
        )

    if path.suffix.lower() != ".txt":
        raise ValueError(
            "Only .txt manuscripts are supported currently."
        )

    text = path.read_text(encoding="utf-8")

    if not text.strip():
        raise ValueError("The manuscript is empty.")

    return text
