"""Recursive text chunking for embedding."""
from app.core.config import settings


def chunk_text(
    text: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[dict]:
    """Split text into overlapping chunks for vector storage.

    Each chunk is a dict with:
        - "text": the chunk content
        - "index": the chunk position
        - "start_char": start character offset in original text
        - "end_char": end character offset in original text

    Uses recursive splitting: first by paragraph, then sentence, then word.
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

    if not text or not text.strip():
        return []

    # Split into paragraphs first
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks = []
    current_chunk = ""
    current_start = 0
    char_pos = 0

    for para in paragraphs:
        if len(current_chunk) + len(para) + 1 <= chunk_size:
            if current_chunk:
                current_chunk += "\n\n" + para
            else:
                current_chunk = para
                current_start = char_pos
        else:
            if current_chunk:
                chunks.append({
                    "text": current_chunk,
                    "index": len(chunks),
                    "start_char": current_start,
                    "end_char": current_start + len(current_chunk),
                })
                # Handle overlap: keep the tail of the current chunk
                overlap_text = current_chunk[-chunk_overlap:] if chunk_overlap > 0 else ""
                current_chunk = overlap_text + "\n\n" + para if overlap_text else para
                current_start = char_pos - len(overlap_text)
            else:
                # Paragraph itself is larger than chunk_size → split by sentences
                sentences = _split_into_sentences(para)
                for sent in sentences:
                    if len(current_chunk) + len(sent) + 1 <= chunk_size:
                        current_chunk = (current_chunk + " " + sent).strip()
                    else:
                        if current_chunk:
                            chunks.append({
                                "text": current_chunk,
                                "index": len(chunks),
                                "start_char": current_start,
                                "end_char": current_start + len(current_chunk),
                            })
                        overlap_text = current_chunk[-chunk_overlap:] if chunk_overlap > 0 else ""
                        current_chunk = (overlap_text + " " + sent).strip() if overlap_text else sent
                        current_start = char_pos
        char_pos += len(para) + 2  # +2 for paragraph separator

    # Final chunk
    if current_chunk.strip():
        chunks.append({
            "text": current_chunk.strip(),
            "index": len(chunks),
            "start_char": current_start,
            "end_char": current_start + len(current_chunk.strip()),
        })

    return chunks


def _split_into_sentences(text: str) -> list[str]:
    """Simple sentence splitting."""
    import re
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if s.strip()]
