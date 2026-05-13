"""Documents API — PDF upload, list, get, delete, summarize."""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from datetime import datetime
from bson import ObjectId
from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.models.document import DocumentUploadResponse, DocumentListItem, DocumentDetail
from app.utils.file_utils import validate_file_extension, validate_file_size
from app.utils.text_utils import extract_preview
from app.services.pdf_service import extract_text_from_pdf
from app.services.chunking_service import chunk_text
from app.services.embedding_service import add_chunks_to_index, remove_document_from_index
from app.services.summarization_service import summarize_text

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    """Upload and process a PDF document."""
    ext = validate_file_extension(file.filename)
    if ext != "pdf":
        raise HTTPException(status_code=400, detail="Only PDF files accepted on this endpoint")

    content = await validate_file_size(file)
    pdf_data = extract_text_from_pdf(content)
    chunks = chunk_text(pdf_data["full_text"])
    summary = await summarize_text(pdf_data["full_text"], context="document")

    db = get_database()
    doc = {
        "user_id": user["id"],
        "filename": file.filename,
        "page_count": pdf_data["page_count"],
        "chunk_count": len(chunks),
        "full_text": pdf_data["full_text"],
        "text_preview": extract_preview(pdf_data["full_text"]),
        "summary": summary,
        "file_size_bytes": len(content),
        "file_data": content,
        "created_at": datetime.utcnow(),
    }
    result = await db.documents.insert_one(doc)
    doc_id = str(result.inserted_id)

    await add_chunks_to_index(user["id"], doc_id, chunks)

    return DocumentUploadResponse(
        id=doc_id, filename=file.filename, page_count=pdf_data["page_count"],
        chunk_count=len(chunks), summary=summary, created_at=doc["created_at"],
    )


@router.get("/", response_model=list[DocumentListItem])
async def list_documents(user: dict = Depends(get_current_user)):
    """List all documents for the current user."""
    db = get_database()
    cursor = db.documents.find(
        {"user_id": user["id"]}, {"full_text": 0, "file_data": 0}
    ).sort("created_at", -1)
    docs = []
    async for doc in cursor:
        docs.append(DocumentListItem(
            id=str(doc["_id"]), filename=doc["filename"],
            page_count=doc["page_count"], created_at=doc["created_at"],
        ))
    return docs


@router.get("/{doc_id}", response_model=DocumentDetail)
async def get_document(doc_id: str, user: dict = Depends(get_current_user)):
    """Get document details."""
    db = get_database()
    doc = await db.documents.find_one(
        {"_id": ObjectId(doc_id), "user_id": user["id"]}, {"file_data": 0, "full_text": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentDetail(
        id=str(doc["_id"]), user_id=doc["user_id"], filename=doc["filename"],
        page_count=doc["page_count"], chunk_count=doc["chunk_count"],
        summary=doc["summary"], text_preview=doc.get("text_preview", ""),
        file_size_bytes=doc.get("file_size_bytes", 0), created_at=doc["created_at"],
    )


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(doc_id: str, user: dict = Depends(get_current_user)):
    """Delete a document and its index."""
    db = get_database()
    result = await db.documents.delete_one({"_id": ObjectId(doc_id), "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Document not found")
    remove_document_from_index(user["id"], doc_id)
