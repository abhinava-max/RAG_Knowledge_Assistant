from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func

from app.db.session import get_db
from app.db.models import QueryLog
from app.schemas.schemas import QueryLogListResponse, QueryLogResponse

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.get("", response_model=QueryLogListResponse)
async def get_logs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    total_result = await db.execute(select(func.count()).select_from(QueryLog))
    total = total_result.scalar() or 0

    result = await db.execute(
        select(QueryLog)
        .order_by(desc(QueryLog.timestamp))
        .offset(offset)
        .limit(limit)
    )
    logs = result.scalars().all()

    return QueryLogListResponse(
        total=total,
        logs=[QueryLogResponse.model_validate(log) for log in logs],
    )