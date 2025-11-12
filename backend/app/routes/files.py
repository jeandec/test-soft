"""Files API routes"""

from typing import List
from fastapi import APIRouter, Query

from ..models import FileInfo, DataResponse
from ..services import ParquetService

router = APIRouter(prefix="/api", tags=["files"])
parquet_service = ParquetService()


@router.get("/files", response_model=List[FileInfo])
def list_parquet_files():
    """List all available Parquet files"""
    return parquet_service.list_files()


@router.get("/data/{filename}", response_model=DataResponse)
def get_parquet_data(
    filename: str,
    page: int = Query(0, ge=0),
    page_size: int = Query(100, ge=1, le=1000),
    sort_by: str = None,
    sort_desc: bool = False,
):
    """Get paginated data from a Parquet file"""
    return parquet_service.get_paginated_data(
        filename=filename,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_desc=sort_desc,
    )
