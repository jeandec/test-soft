"""Parquet file operations service"""

from pathlib import Path
from typing import List, Dict, Any
import polars as pl
from fastapi import HTTPException

from ..config import config
from ..models import FileInfo


class ParquetService:
    """Service for Parquet file operations"""

    def __init__(self):
        self.parquet_dir = config.PARQUET_DIR

    def list_files(self) -> List[FileInfo]:
        """List all available Parquet files"""
        if not self.parquet_dir.exists():
            return []

        files = []
        for parquet_file in self.parquet_dir.glob("*.parquet"):
            try:
                df = pl.read_parquet(parquet_file)
                files.append(
                    FileInfo(
                        filename=parquet_file.name,
                        rows=len(df),
                        columns=len(df.columns),
                        column_names=df.columns,
                    )
                )
            except Exception as e:
                files.append(FileInfo(filename=parquet_file.name, error=str(e)))

        return files

    def get_file_path(self, filename: str) -> Path:
        """Get full path for a Parquet file"""
        parquet_path = self.parquet_dir / filename

        if not parquet_path.exists() or not filename.endswith(".parquet"):
            raise HTTPException(status_code=404, detail="Fichier non trouvé")

        return parquet_path

    def load_dataframe(self, filename: str) -> pl.DataFrame:
        """Load a Parquet file as a DataFrame"""
        parquet_path = self.get_file_path(filename)
        return pl.read_parquet(parquet_path)

    def get_paginated_data(
        self,
        filename: str,
        page: int = 0,
        page_size: int = 100,
        sort_by: str = None,
        sort_desc: bool = False,
    ) -> Dict[str, Any]:
        """Get paginated data from a Parquet file"""
        try:
            df = self.load_dataframe(filename)

            # Sort if requested
            if sort_by and sort_by in df.columns:
                df = df.sort(sort_by, descending=sort_desc)

            # Pagination
            total_rows = len(df)
            start = page * page_size
            df_page = df.slice(start, page_size)

            return {
                "data": df_page.to_dicts(),
                "total_rows": total_rows,
                "page": page,
                "page_size": page_size,
                "total_pages": (total_rows + page_size - 1) // page_size,
                "columns": df.columns,
            }
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Erreur lors de la lecture: {str(e)}"
            )

    def get_schema(self, filename: str) -> Dict[str, Any]:
        """Get schema information for a Parquet file"""
        try:
            df = self.load_dataframe(filename)

            schema_info = []
            for col in df.columns:
                dtype = str(df[col].dtype)
                schema_info.append(
                    {"name": col, "type": dtype, "nullable": df[col].null_count() > 0}
                )

            return {
                "columns": schema_info,
                "total_rows": len(df),
                "total_columns": len(df.columns),
            }
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Erreur lors de la lecture: {str(e)}"
            )
