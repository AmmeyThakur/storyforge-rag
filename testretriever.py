
from app.document_loader import load_manuscript
from app.text_chunker import chunk_text
from app.vectore_store import store_chunks
from app.retriever import retrieve_context


# Step 1: Load the manuscript
manuscript = load_manuscript(
    "data/manuscripts/sample_story.txt"
)

# Step 2: Split it into chunks
chunks = chunk_text(
    manuscript,
    chunk_size=500,
    overlap=100
)

print(f"Loaded {len(chunks)} chunks.")

# Step 3: Store embeddings in ChromaDB
stored = store_chunks(
    chunks,
    manuscript_id="sample_story"
)

print(f"Stored {stored} chunks successfully!")

# Step 4: Search the manuscript
query = "Why does Alex struggle to trust people?"

results = retrieve_context(
    query=query,
    manuscript_id="sample_story",
    top_k=3
)

print(f"\nQuery: {query}")
print("\nRetrieved passages:")

for index, result in enumerate(results, start=1):
    print(f"\n--- Result {index} ---")
    print(f"Distance: {result['distance']:.4f}")
    print(result["text"])
