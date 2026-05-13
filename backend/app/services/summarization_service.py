"""Summarization service using Gemini."""
from app.services.gemini_client import chat_completion


async def summarize_text(text: str, context: str = "document") -> str:
    """Generate a concise summary of the given text.

    Args:
        text: The text to summarize.
        context: Type of content ("document", "transcript", "conversation").

    Returns:
        Summary string.
    """
    if not text or not text.strip():
        return "No content to summarize."

    # Truncate very long texts to fit within token limits
    max_chars = 100_000
    if len(text) > max_chars:
        text = text[:max_chars] + "\n\n[Content truncated for summarization...]"

    system_prompt = (
        f"You are a summarization expert. Summarize the following {context} "
        "in a clear, concise manner. Highlight key points, main themes, and "
        "important details. Keep the summary under 500 words."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Please summarize this {context}:\n\n{text}"},
    ]

    response = await chat_completion(messages, temperature=0.2, max_tokens=1024)
    return response.choices[0].message.content.strip()


async def summarize_multiple(items: list[dict]) -> str:
    """Summarize multiple documents/media items together.

    Args:
        items: List of {"title": str, "content": str} dicts.

    Returns:
        Combined summary string.
    """
    if not items:
        return "No content to summarize."

    combined = "\n\n---\n\n".join(
        f"**{item['title']}**:\n{item['content']}" for item in items
    )

    return await summarize_text(combined, context="collection of documents")
