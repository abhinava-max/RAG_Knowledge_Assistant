import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import QueryLog
from app.schemas.schemas import QueryRequest, QueryResponse
from app.services.rag_chain import run_rag_query

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/query", tags=["Query"])


@router.post("", response_model=QueryResponse)
async def query(
    request: QueryRequest,
    db: AsyncSession = Depends(get_db),
):
    question = request.question.strip()

    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        response = run_rag_query(question)
    except RuntimeError as e:
        logger.exception("RAG query failed")
        raise HTTPException(status_code=503, detail=str(e))
    except Exception:
        logger.exception("Unexpected query failure")
        raise HTTPException(
            status_code=500,
            detail="Unexpected error while processing query.",
        )

    try:
        accuracy = {"high": 0.9, "medium": 0.7, "low": 0.4}.get(response.confidence, 0.5)

        db.add(
            QueryLog(
                question=question,
                answer=response.answer,
                document_names_used=list({s.document_name for s in response.sources}),
                chunks_retrieved=len(response.sources),
                tokens_consumed=response.tokens_used,
                confidence_level=response.confidence,
                self_rated_accuracy=accuracy,
                had_relevant_results=1 if response.had_relevant_results else 0,
            )
        )
        await db.commit()

    except Exception as e:
        logger.warning("Failed to log query: %s", e)

    return response