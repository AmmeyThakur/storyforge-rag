
import re
import uuid
from pathlib import Path

from app.text_chunker import chunk_manuscript
from app.vectore_store import store_chunks, collection


MANUSCRIPT_DIR = Path("data/manuscripts")
MANUSCRIPT_DIR.mkdir(parents=True, exist_ok=True)


def create_manuscript_id(filename: str) -> str:
    stem = Path(filename).stem.lower()

    safe_name = re.sub(r"[^a-z0-9]+", "_", stem).strip("_")

    if not safe_name:
        safe_name = "manuscript"

    return f"{safe_name}_{uuid.uuid4().hex[:8]}"


def ingest_uploaded_manuscript(
    filename: str,
    content: bytes
) -> dict:

    if not filename.lower().endswith(".txt"):
        raise ValueError("Only .txt manuscripts are supported.")

    if not content:
        raise ValueError("Uploaded manuscript is empty.")

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("Manuscript must be UTF-8 encoded.")

    manuscript_id = create_manuscript_id(filename)

    # Validate chapter structure before saving
    chunks, chapter_numbers = chunk_manuscript(
        text,
        chunk_size=500,
        overlap=100
    )

    if not chunks:
        raise ValueError("No manuscript chunks were generated.")

    path = MANUSCRIPT_DIR / f"{manuscript_id}.txt"

    try:
        path.write_text(text, encoding="utf-8")

        store_chunks(
            chunks=chunks,
            manuscript_id=manuscript_id,
            chapter_numbers=chapter_numbers
        )

    except Exception:
        # Remove partially indexed data if ingestion fails.
        try:
            existing = collection.get(
                where={"manuscript_id": manuscript_id}
            )
            if existing["ids"]:
                collection.delete(ids=existing["ids"])
        finally:
            path.unlink(missing_ok=True)
        raise

    return {
        "manuscript_id": manuscript_id,
        "filename": filename,
        "chapters": len(set(chapter_numbers)),
        "chunks": len(chunks),
        "status": "ready"
    }

def list_manuscripts() -> list[dict]:
    manuscripts = []

    for path in sorted(MANUSCRIPT_DIR.glob("*.txt")):
        manuscript_id = path.stem

        # Query only chunks belonging to this manuscript.
        records = collection.get(
            where={"manuscript_id": manuscript_id},
            include=["metadatas"]
        )

        metadata = records.get("metadatas") or []
        chapter_numbers = sorted({
            item["chapter_number"]
            for item in metadata
            if item and isinstance(item.get("chapter_number"), int)
        })

        manuscripts.append({
            "manuscript_id": manuscript_id,
            "filename": path.name,
            "chapters": len(chapter_numbers),
            "next_chapter": max(chapter_numbers, default=0) + 1,
            "chunks": len(records["ids"]),
            "status": "ready" if records["ids"] else "not_indexed"
        })

    return manuscripts
