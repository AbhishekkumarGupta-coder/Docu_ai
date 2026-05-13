"""Chat API — SSE streaming Q&A and session management."""
import json
from fastapi import APIRouter, Depends, HTTPException, status
from sse_starlette.sse import EventSourceResponse
from datetime import datetime
from bson import ObjectId
from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.models.chat import (
    ChatRequest, ChatResponse, ChatSessionItem,
    SummarizeRequest, SummarizeResponse,
)
from app.services.qa_service import answer_question
from app.services.summarization_service import summarize_multiple
from app.services.timestamp_service import extract_timestamps_for_topic

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/ask", response_model=ChatResponse)
async def ask_question(payload: ChatRequest, user: dict = Depends(get_current_user)):
    """Ask a question (non-streaming)."""
    db = get_database()
    session_id = payload.session_id
    chat_history = []

    if session_id:
        session = await db.chat_sessions.find_one(
            {"_id": ObjectId(session_id), "user_id": user["id"]}
        )
        if session:
            chat_history = session.get("messages", [])

    answer, sources = await answer_question(
        user_id=user["id"], question=payload.question,
        chat_history=chat_history,
        document_ids=payload.document_ids, media_ids=payload.media_ids,
    )

    # Check for timestamp references in media
    timestamp_refs = []
    if payload.media_ids:
        for mid in payload.media_ids:
            media_doc = await db.media.find_one(
                {"_id": ObjectId(mid), "user_id": user["id"]},
                {"timestamps": 1, "transcript": 1},
            )
            if media_doc and media_doc.get("timestamps"):
                refs = await extract_timestamps_for_topic(
                    media_doc.get("transcript", ""),
                    media_doc["timestamps"], payload.question,
                )
                for r in refs:
                    r["media_id"] = mid
                timestamp_refs.extend(refs)

    # Save to session
    now = datetime.utcnow()
    user_msg = {"role": "user", "content": payload.question, "created_at": now.isoformat()}
    asst_msg = {
        "role": "assistant", "content": answer, "sources": sources,
        "timestamp_refs": timestamp_refs, "created_at": now.isoformat(),
    }

    if session_id:
        await db.chat_sessions.update_one(
            {"_id": ObjectId(session_id)},
            {"$push": {"messages": {"$each": [user_msg, asst_msg]}},
             "$set": {"updated_at": now}, "$inc": {"message_count": 2}},
        )
    else:
        session_doc = {
            "user_id": user["id"],
            "title": payload.question[:80],
            "messages": [user_msg, asst_msg],
            "message_count": 2,
            "created_at": now, "updated_at": now,
        }
        result = await db.chat_sessions.insert_one(session_doc)
        session_id = str(result.inserted_id)

    return ChatResponse(
        session_id=session_id, answer=answer,
        sources=sources, timestamp_refs=timestamp_refs,
    )


@router.post("/ask/stream")
async def ask_question_stream(payload: ChatRequest, user: dict = Depends(get_current_user)):
    """Ask a question with SSE streaming response."""
    db = get_database()
    chat_history = []
    if payload.session_id:
        session = await db.chat_sessions.find_one(
            {"_id": ObjectId(payload.session_id), "user_id": user["id"]}
        )
        if session:
            chat_history = session.get("messages", [])

    stream, sources = await answer_question(
        user_id=user["id"], question=payload.question,
        chat_history=chat_history,
        document_ids=payload.document_ids, media_ids=payload.media_ids,
        stream=True,
    )

    async def event_generator():
        full_answer = ""
        yield {"event": "sources", "data": json.dumps(sources)}
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                full_answer += delta.content
                yield {"event": "token", "data": delta.content}
        yield {"event": "done", "data": json.dumps({"answer": full_answer})}

        # Save session after stream completes
        now = datetime.utcnow()
        user_msg = {"role": "user", "content": payload.question, "created_at": now.isoformat()}
        asst_msg = {"role": "assistant", "content": full_answer, "sources": sources, "created_at": now.isoformat()}
        if payload.session_id:
            await db.chat_sessions.update_one(
                {"_id": ObjectId(payload.session_id)},
                {"$push": {"messages": {"$each": [user_msg, asst_msg]}},
                 "$set": {"updated_at": now}, "$inc": {"message_count": 2}},
            )

    return EventSourceResponse(event_generator())


@router.get("/sessions", response_model=list[ChatSessionItem])
async def list_sessions(user: dict = Depends(get_current_user)):
    """List all chat sessions."""
    db = get_database()
    cursor = db.chat_sessions.find(
        {"user_id": user["id"]}, {"messages": 0}
    ).sort("updated_at", -1)
    items = []
    async for s in cursor:
        items.append(ChatSessionItem(
            id=str(s["_id"]), title=s["title"],
            message_count=s["message_count"],
            created_at=s["created_at"], updated_at=s["updated_at"],
        ))
    return items


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: str, user: dict = Depends(get_current_user)):
    """Delete a chat session."""
    db = get_database()
    result = await db.chat_sessions.delete_one(
        {"_id": ObjectId(session_id), "user_id": user["id"]}
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Session not found")


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize(payload: SummarizeRequest, user: dict = Depends(get_current_user)):
    """Summarize selected documents and media."""
    db = get_database()
    items = []
    for did in payload.document_ids:
        doc = await db.documents.find_one(
            {"_id": ObjectId(did), "user_id": user["id"]}, {"summary": 1, "filename": 1}
        )
        if doc:
            items.append({"title": doc["filename"], "content": doc["summary"]})
    for mid in payload.media_ids:
        doc = await db.media.find_one(
            {"_id": ObjectId(mid), "user_id": user["id"]}, {"summary": 1, "filename": 1}
        )
        if doc:
            items.append({"title": doc["filename"], "content": doc["summary"]})

    if not items:
        raise HTTPException(status_code=404, detail="No content found to summarize")

    summary = await summarize_multiple(items)
    return SummarizeResponse(summary=summary, sources=[{"title": i["title"]} for i in items])
