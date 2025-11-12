"""Queries API routes"""

from fastapi import APIRouter

from ..models import QueryRequest, QueryResponse
from ..services import QueryService

router = APIRouter(prefix="/api", tags=["queries"])
query_service = QueryService()


@router.post("/query", response_model=QueryResponse)
async def execute_polars_query(request: QueryRequest):
    """Translate a user request to Polars code via Claude and execute it"""
    return query_service.execute_query(
        user_query=request.query,
        filename=request.filename,
    )
