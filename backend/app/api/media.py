"""Media API — audio/video upload, list, get, delete, stream."""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from fastapi.responses import StreamingResponse
from datetime import datetime
from bson import ObjectId
import io
from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.models.media import MediaUploadResponse, MediaListItem, MediaDetail
from app.utils.file_utils import validate_file_extension, validate_file_size, get_file_type
from app.utils.text_utils import truncate
from app.services.transcription_service import transcribe_media
from app.services.chunking_service import chunk_text
from app.services.embedding_service import add_chunks_to_index, remove_document_from_index
from app.services.summarization_service import summarize_text

router = APIRouter(prefix="/media", tags=["Media"])

MEDIA_MIME = {
    "mp3": "audio/mpeg", "wav": "audio/wav", "m4a": "audio/mp4",
    "ogg": "audio/ogg", "mp4": "video/mp4", "webm": "video/webm",
}


@router.post("/upload", response_model=MediaUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_media(
    file: UploadFile = File(...), user: dict = Depends(get_current_user),
):
    """Upload and process an audio/video file."""
    ext = validate_file_extension(file.filename)
    file_type = get_file_type(ext)
    if file_type not in ("audio", "video"):
        raise HTTPException(status_code=400, detail="Only audio/video files accepted")

    content = await validate_file_size(file)
    transcription = await transcribe_media(content, file.filename)
    transcript = transcription["transcript"]
    summary = await summarize_text(transcript, context="transcript")
    chunks = chunk_text(transcript)

    db = get_database()
    doc = {
        "user_id": user["id"], "filename": file.filename, "media_type": file_type,
        "duration_seconds": transcription["duration_seconds"],
        "transcript": transcript, "summary": summary,
        "timestamps": transcription["timestamps"],
        "chunk_count": len(chunks), "file_size_bytes": len(content),
        "file_data": content, "created_at": datetime.utcnow(),
    }
    result = await db.media.insert_one(doc)
    media_id = str(result.inserted_id)
    await add_chunks_to_index(user["id"], media_id, chunks)

    return MediaUploadResponse(
        id=media_id, filename=file.filename, media_type=file_type,
        duration_seconds=transcription["duration_seconds"],
        transcript_preview=truncate(transcript), summary=summary,
        created_at=doc["created_at"],
    )


@router.get("/", response_model=list[MediaListItem])
async def list_media(user: dict = Depends(get_current_user)):
    """List all media files for the current user."""
    db = get_database()
    cursor = db.media.find(
        {"user_id": user["id"]}, {"transcript": 0, "file_data": 0}
    ).sort("created_at", -1)
    items = []
    async for doc in cursor:
        items.append(MediaListItem(
            id=str(doc["_id"]), filename=doc["filename"],
            media_type=doc["media_type"],
            duration_seconds=doc["duration_seconds"], created_at=doc["created_at"],
        ))
    return items


@router.get("/{media_id}", response_model=MediaDetail)
async def get_media(media_id: str, user: dict = Depends(get_current_user)):
    """Get media details with transcript and timestamps."""
    db = get_database()
    doc = await db.media.find_one(
        {"_id": ObjectId(media_id), "user_id": user["id"]}, {"file_data": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Media not found")
    return MediaDetail(
        id=str(doc["_id"]), user_id=doc["user_id"], filename=doc["filename"],
        media_type=doc["media_type"], duration_seconds=doc["duration_seconds"],
        transcript=doc["transcript"], summary=doc["summary"],
        timestamps=doc.get("timestamps", []),
        file_size_bytes=doc.get("file_size_bytes", 0), created_at=doc["created_at"],
    )


@router.get("/{media_id}/stream")
async def stream_media(
    media_id: str,
    token: str | None = None,
    user: dict = Depends(get_current_user),
):
    """Stream the raw media file for playback.
    Accepts auth via Bearer header OR ?token= query param (needed for <video> tags).
    """
    db = get_database()
    doc = await db.media.find_one(
        {"_id": ObjectId(media_id), "user_id": user["id"]}, {"file_data": 1, "filename": 1}
    )
    if not doc or "file_data" not in doc:
        raise HTTPException(status_code=404, detail="Media file not found")
    ext = doc["filename"].rsplit(".", 1)[-1].lower()
    mime = MEDIA_MIME.get(ext, "application/octet-stream")
    file_size = len(doc["file_data"])
    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(file_size),
        "Cache-Control": "no-cache",
    }
    return StreamingResponse(
        io.BytesIO(doc["file_data"]),
        media_type=mime,
        headers=headers,
    )


@router.delete("/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_media(media_id: str, user: dict = Depends(get_current_user)):
    """Delete a media file and its index."""
    db = get_database()
    result = await db.media.delete_one({"_id": ObjectId(media_id), "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Media not found")
    remove_document_from_index(user["id"], media_id)