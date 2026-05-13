"""RAG Q&A pipeline — retrieve relevant chunks then generate answers."""
from app.services.embedding_service import search_similar
from app.services.gemini_client import chat_completion


SYSTEM_PROMPT = """You are DocuAI, an intelligent assistant that answers questions based on uploaded documents and media files.

Rules:
1. ONLY answer based on the provided context. If the context doesn't contain enough information, say so.
2. Cite your sources by referencing document names and relevant sections.
3. If timestamps are available, reference them so the user can jump to the relevant portion.
4. Be concise but thorough. Format your response with markdown when helpful.
5. If the question is ambiguous, ask for clarification.
"""


async def answer_question(
    user_id: str,
    question: str,
    chat_history: list[dict] | None = None,
    document_ids: list[str] | None = None,
    media_ids: list[str] | None = None,
    stream: bool = False,
):
    """Answer a question using RAG (Retrieval-Augmented Generation).

    Args:
        user_id: The user asking the question.
        question: The user's question.
        chat_history: Previous messages for context.
        document_ids: Restrict search to specific documents.
        media_ids: Restrict search to specific media files.
        stream: If True, return a streaming response.

    Returns:
        Response object or async stream.
    """
    # Combine doc_ids and media_ids for search
    search_ids = []
    if document_ids:
        search_ids.extend(document_ids)
    if media_ids:
        search_ids.extend(media_ids)

    # Retrieve relevant chunks
    relevant_chunks = await search_similar(
        user_id=user_id,
        query=question,
        doc_ids=search_ids or None,
    )

    # Build context from retrieved chunks
    context_parts = []
    sources = []
    for chunk in relevant_chunks:
        context_parts.append(chunk["text"])
        sources.append({
            "doc_id": chunk["doc_id"],
            "chunk_index": chunk["chunk_index"],
            "score": chunk["score"],
            "text_preview": chunk["text"][:200],
        })

    context_text = "\n\n---\n\n".join(context_parts) if context_parts else "No relevant context found."

    # Build messages
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if chat_history:
        for msg in chat_history[-10:]:  # Keep last 10 messages for context
            messages.append({"role": msg["role"], "content": msg["content"]})

    user_message = (
        f"Context from uploaded files:\n\n{context_text}\n\n"
        f"---\n\nUser question: {question}"
    )
    messages.append({"role": "user", "content": user_message})

    response = await chat_completion(messages, stream=stream)

    if stream:
        return response, sources

    answer = response.choices[0].message.content.strip()
    return answer, sources
