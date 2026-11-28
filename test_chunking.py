
from app.document_loader import load_manuscript
from app.text_chunker import chunk_text

manuscript = load_manuscript(
    "data/manuscripts/sample_story.txt"
)

chunks = chunk_text(
    manuscript,
    chunk_size=500,
    overlap=100
)

print("Manuscript loaded successfully!")
print(f"Total characters: {len(manuscript)}")
print(f"Total chunks: {len(chunks)}")

for index, chunk in enumerate(chunks, start=1):
    print(f"\n--- Chunk {index} ---")
    print(chunk)
