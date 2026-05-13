"""Timestamp extraction service — find relevant media timestamps for a topic."""
from app.services.gemini_client import chat_completion
import json


async def extract_timestamps_for_topic(
    transcript: str, timestamps: list[dict], topic: str,
) -> list[dict]:
    """Find timestamps in a media transcript that relate to a specific topic."""
    if not timestamps:
        return []

    topic_lower = topic.lower()
    keyword_matches = []
    for ts in timestamps:
        text_lower = ts.get("text", "").lower()
        if topic_lower in text_lower or topic_lower in ts.get("topic", "").lower():
            keyword_matches.append({**ts, "relevance": "keyword_match"})

    if keyword_matches:
        return keyword_matches[:5]

    ts_text = "\n".join(
        f"[{ts.get('start_seconds', 0):.1f}s - {ts.get('end_seconds', 0):.1f}s]: {ts.get('text', '')}"
        for ts in timestamps
    )
    messages = [
        {"role": "system", "content": "Find relevant timestamps for a topic. Return JSON array with start_seconds, end_seconds, text, relevance keys. Max 5. ONLY valid JSON."},
        {"role": "user", "content": f"Topic: {topic}\n\nSegments:\n{ts_text}"},
    ]
    response = await chat_completion(messages, temperature=0.1, max_tokens=1024)
    raw = response.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
    try:
        results = json.loads(raw)
        return results[:5] if isinstance(results, list) else []
    except json.JSONDecodeError:
        return []
