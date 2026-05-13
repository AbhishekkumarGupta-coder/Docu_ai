"""Text processing utilities."""
import re


def clean_text(text: str) -> str:
    """Normalize whitespace and remove null bytes from extracted text."""
    text = text.replace("\x00", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def truncate(text: str, max_length: int = 500) -> str:
    """Truncate text to max_length, appending '…' if truncated."""
    if len(text) <= max_length:
        return text
    return text[:max_length].rstrip() + "…"


def format_seconds(seconds: float) -> str:
    """Convert seconds to HH:MM:SS format."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def extract_preview(text: str, max_chars: int = 300) -> str:
    """Extract a clean preview from the beginning of text."""
    preview = clean_text(text)[:max_chars]
    # Try to break at a sentence boundary
    last_period = preview.rfind(".")
    if last_period > max_chars // 2:
        return preview[: last_period + 1]
    return preview + "…" if len(text) > max_chars else preview
