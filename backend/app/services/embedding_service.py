"""FAISS vector embedding index for RAG retrieval."""
import os
import json
import numpy as np
import faiss
from app.core.config import settings
from app.services.gemini_client import get_embeddings

# In-memory index store keyed by user_id
_indexes: dict[str, dict] = {}


async def add_chunks_to_index(
    user_id: str,
    doc_id: str,
    chunks: list[dict],
) -> int:
    """Embed chunks and add them to the user's FAISS index.

    Args:
        user_id: Owner user ID.
        doc_id: Document or media ID these chunks belong to.
        chunks: List of {"text": ..., "index": ..., ...} dicts.

    Returns:
        Number of chunks added.
    """
    if not chunks:
        return 0

    texts = [c["text"] for c in chunks]
    embeddings = await get_embeddings(texts)
    vectors = np.array(embeddings, dtype=np.float32)

    if user_id not in _indexes:
        dim = vectors.shape[1]
        index = faiss.IndexFlatIP(dim)  # Inner product (cosine after normalization)
        _indexes[user_id] = {
            "index": index,
            "metadata": [],
        }

    store = _indexes[user_id]
    # Normalize for cosine similarity
    faiss.normalize_L2(vectors)
    store["index"].add(vectors)

    for chunk in chunks:
        store["metadata"].append({
            "doc_id": doc_id,
            "text": chunk["text"],
            "chunk_index": chunk["index"],
            "start_char": chunk.get("start_char", 0),
            "end_char": chunk.get("end_char", 0),
        })

    return len(chunks)


async def search_similar(
    user_id: str,
    query: str,
    top_k: int | None = None,
    doc_ids: list[str] | None = None,
) -> list[dict]:
    """Search for similar chunks in the user's index.

    Args:
        user_id: Owner user ID.
        query: Search query text.
        top_k: Number of results to return.
        doc_ids: Optional list of document IDs to restrict search to.

    Returns:
        List of {"text": ..., "doc_id": ..., "score": ..., ...} dicts.
    """
    top_k = top_k or settings.TOP_K_RESULTS

    if user_id not in _indexes:
        return []

    store = _indexes[user_id]
    if store["index"].ntotal == 0:
        return []

    query_embedding = await get_embeddings([query])
    query_vector = np.array(query_embedding, dtype=np.float32)
    faiss.normalize_L2(query_vector)

    # Search more than needed to allow filtering
    search_k = min(top_k * 3, store["index"].ntotal)
    scores, indices = store["index"].search(query_vector, search_k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(store["metadata"]):
            continue
        meta = store["metadata"][idx]
        if doc_ids and meta["doc_id"] not in doc_ids:
            continue
        results.append({
            **meta,
            "score": float(score),
        })
        if len(results) >= top_k:
            break

    return results


def remove_document_from_index(user_id: str, doc_id: str) -> int:
    """Remove all chunks for a document from the user's index.

    Note: FAISS doesn't support deletion natively. We rebuild the index
    without the removed document's vectors.

    Returns:
        Number of chunks removed.
    """
    if user_id not in _indexes:
        return 0

    store = _indexes[user_id]
    old_meta = store["metadata"]

    keep_indices = [i for i, m in enumerate(old_meta) if m["doc_id"] != doc_id]
    removed = len(old_meta) - len(keep_indices)

    if removed == 0:
        return 0

    if not keep_indices:
        # Remove entire index
        del _indexes[user_id]
        return removed

    # Rebuild index with remaining vectors
    all_vectors = faiss.rev_swig_ptr(
        store["index"].get_xb(), store["index"].ntotal * store["index"].d
    )
    all_vectors = np.reshape(all_vectors, (store["index"].ntotal, store["index"].d))

    keep_vectors = all_vectors[keep_indices]
    new_index = faiss.IndexFlatIP(store["index"].d)
    new_index.add(keep_vectors)

    store["index"] = new_index
    store["metadata"] = [old_meta[i] for i in keep_indices]

    return removed


def clear_user_index(user_id: str):
    """Remove entire index for a user."""
    _indexes.pop(user_id, None)
