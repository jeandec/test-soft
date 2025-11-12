"""Request models"""

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Query request model"""

    query: str = Field(..., min_length=1, description="User query in natural language")
    filename: str = Field(..., min_length=1, description="Parquet filename to query")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "Combien de lignes contiennent 'Paris' ?",
                "filename": "data.parquet",
            }
        }
