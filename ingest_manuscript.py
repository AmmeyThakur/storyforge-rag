
from app.document_loader import load_manuscript
from app.text_chunker import chunk_manuscript
from app.vectore_store import store_chunks, collection


def main():
    manuscript_id = "sample_story"

    # Load manuscript
    manuscript = load_manuscript(
        "data/manuscripts/sample_story.txt"
    )

    # Split by chapter and generate chunks
    chunks, chapter_numbers = chunk_manuscript(
        manuscript,
        chunk_size=500,
        overlap=100
    )

    print(f"Total chunks: {len(chunks)}")
    print(f"Chapter numbers: {chapter_numbers}")

    # Remove old records for this manuscript only
    existing = collection.get(
        where={"manuscript_id": manuscript_id}
    )

    if existing["ids"]:
        collection.delete(ids=existing["ids"])
        print("Removed old manuscript embeddings.")

    # Store chunks with chapter metadata
    stored = store_chunks(
        chunks=chunks,
        manuscript_id=manuscript_id,
        chapter_numbers=chapter_numbers
    )

    print(f"Successfully stored {stored} chunks!")


if __name__ == "__main__":
    main()
