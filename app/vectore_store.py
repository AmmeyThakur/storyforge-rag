
from pathlib import Path
import chromadb

from app.embeddings import generate_embeddings

DB_PATH = Path("data/chroma_db")
COLLECTION_NAME = "story_chunks"

DB_PATH.mkdir(parents=True, exist_ok=True)

client = chromadb.PersistentClient(path=str(DB_PATH))

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)



def store_chunks(
    chunks: list[str],
    manuscript_id: str,
    chapter_numbers: list[int]
):
    if not chunks:
        raise ValueError("No chunks provided.")

    if len(chunks) != len(chapter_numbers):
        raise ValueError(
            "Every chunk must have a chapter number."
        )

    if any(n < 1 for n in chapter_numbers):
        raise ValueError("Invalid chapter number.")

    ids = [
        f"{manuscript_id}_chunk_{i}"
        for i in range(len(chunks))
    ]

    metadatas = [
        {
            "manuscript_id": manuscript_id,
            "chunk_index": i,
            "chapter_number": chapter_numbers[i]
        }
        for i in range(len(chunks))
    ]

    embeddings = generate_embeddings(chunks)

    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)

