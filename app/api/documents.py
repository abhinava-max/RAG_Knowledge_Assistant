import uuid
import logging

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models import Document, DocumentChunk
from app.schemas.schemas import UploadResponse, DocumentListResponse, DocumentResponse
from app.services.text_extractor import extract_text
from app.services.vector_store import embed_and_store, delete_document

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED = {"pdf", "txt", "docx"}
MAX_SIZE = 20 * 1024 * 1024

STATUS_PROCESSING = "processing"
STATUS_READY = "ready"
STATUS_FAILED = "failed"


@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    filename = file.filename or "unknown"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext not in ALLOWED:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '.{ext}'. Allowed: pdf, txt, docx",
        )

    file_bytes = await file.read()

    if not file_bytes:
        raise HTTPException(status_code=400, detail="File is empty.")

    if len(file_bytes) > MAX_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds 20MB limit.")

    doc_id = uuid.uuid4()
    doc = Document(
        id=doc_id,
        name=filename,
        file_type=ext,
        status=STATUS_PROCESSING,
        file_size_bytes=len(file_bytes),
    )

    db.add(doc)
    await db.flush()

    try:
        raw_text, file_type = extract_text(file_bytes, filename)

        if not raw_text or not raw_text.strip():
            raise ValueError("No readable text found in the document.")

        chunk_records = embed_and_store(raw_text, str(doc_id), filename)

        for cr in chunk_records:
            db.add(
                DocumentChunk(
                    document_id=doc_id,
                    chunk_index=cr["chunk_index"],
                    vector_id=cr["vector_id"],
                    text_preview=cr["text_preview"],
                    token_count=cr["token_count"],
                )
            )

        doc.status = STATUS_READY
        doc.chunk_count = len(chunk_records)
        doc.file_type = file_type

        await db.commit()

        return UploadResponse(
            message="Document uploaded and indexed successfully.",
            document_id=doc_id,
            document_name=filename,
            chunks_created=len(chunk_records),
            status=STATUS_READY,
        )

    except Exception as e:
        await db.rollback()

        try:
            delete_document(str(doc_id))
        except Exception:
            logger.warning("Vector store cleanup failed for document %s", doc_id)

        logger.exception("Upload failed for '%s'", filename)

        raise HTTPException(
            status_code=500,
            detail=f"Failed to process document: {str(e)}",
        )