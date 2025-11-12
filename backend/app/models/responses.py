"""Response models"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class FileInfo(BaseModel):
    """File information model"""

    filename: str
    rows: Optional[int] = None
    columns: Optional[int] = None
    column_names: Optional[List[str]] = None
    error: Optional[str] = None


class DataResponse(BaseModel):
    """Data response model"""

    data: List[Dict[str, Any]]
    columns: List[str]
    total_rows: int
    page: Optional[int] = None
    page_size: Optional[int] = None
    total_pages: Optional[int] = None


class QueryResponse(BaseModel):
    """Query response model"""

    success: bool
    data: Optional[List[Dict[str, Any]]] = None
    columns: Optional[List[str]] = None
    total_rows: Optional[int] = None
    limited: Optional[bool] = None
    polars_code: Optional[str] = None
    tasks_executed: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None
    message: Optional[str] = None
    suggestion: Optional[str] = None
    generated_code: Optional[str] = None
    missing_columns: Optional[List[str]] = None


class ErrorResponse(BaseModel):
    """Error response model"""

    error: str
    message: str
    suggestion: Optional[str] = None
    generated_code: Optional[str] = None
    missing_columns: Optional[List[str]] = None
