
from app.embeddings import generate_embeddings
from app.vectore_store import collection



def retrieve_context(
    query: str,
    manuscript_id: str,
    top_k: int = 3,
    up_to_chapter: int | None = None
) -> list[dict]:

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be positive.")

    filters = [
        {"manuscript_id": {"$eq": manuscript_id}}
    ]

    if up_to_chapter is not None:
        filters.append({
            "chapter_number": {"$lte": up_to_chapter}
        })

    query_embedding = generate_embeddings([query])[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"$and": filters} if len(filters) > 1 else filters[0],
        include=["documents", "metadatas", "distances"]
    )

    return [
        {
            "id": chunk_id,
            "text": document,
            "metadata": metadata,
            "distance": distance
        }
        for chunk_id, document, metadata, distance in zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )
    ]

