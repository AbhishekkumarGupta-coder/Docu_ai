"""Audio/video transcription using Gemini multimodal."""
from app.services.gemini_client import transcribe_with_gemini
from app.utils.file_utils import get_file_type


async def transcribe_media(
    file_bytes: bytes,
    filename: str,
) -> dict:
    """Transcribe an audio or video file using Gemini.

    Returns:
        {
            "transcript": str,
            "timestamps": list[dict],
            "duration_seconds": float,
            "media_type": str,
        }
    """
    ext = filename.rsplit(".", 1)[-1].lower()
    media_type = get_file_type(ext)

    if media_type not in ("audio", "video"):
        raise ValueError(f"Unsupported media type for transcription: {ext}")

    result = transcribe_with_gemini(file_bytes, filename, media_type)
    # Handle both sync and async returns
    if hasattr(result, "__await__"):
        result = await result

    return {
        "transcript": result.get("transcript", ""),
        "timestamps": result.get("timestamps", []),
        "duration_seconds": result.get("duration_seconds", 0.0),
        "media_type": media_type,
    }
