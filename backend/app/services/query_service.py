"""Query execution service"""

import uuid
import polars as pl
from time import time
from datetime import datetime
from typing import Dict, Any, List
from fastapi import HTTPException

from ..config import config
from ..models.tasks import Task, TaskResult
from ..utils.logging import log_query
from ..utils.validation import validate_polars_code, validate_columns_in_code
from ..utils.security import is_valid_polars_scope
from .claude_service import ClaudeService
from .parquet_service import ParquetService
from .task_parser import TaskParser


class QueryService:
    """Service for query execution"""

    def __init__(self):
        self.parquet_service = ParquetService()
        self.claude_service = ClaudeService()
        self.task_parser = TaskParser()

    def execute_query(self, user_query: str, filename: str) -> Dict[str, Any]:
        """Execute a query on a Parquet file"""
        query_id = str(uuid.uuid4())
        start_time = time()
        timestamp = datetime.utcnow().isoformat()

        # Initialize log entry
        log_entry = {
            "query_id": query_id,
            "timestamp": timestamp,
            "user_query": user_query,
            "filename": filename,
            "status": "started",
        }

        # Get schema info
        schema_info = self.parquet_service.get_schema(filename)
        log_entry["schema_info"] = {
            "total_rows": schema_info.get("total_rows"),
            "num_columns": len(schema_info.get("columns", [])),
        }

        # Parse query into tasks
        tasks = self.task_parser.parse_query(user_query)
        log_entry["tasks"] = {"count": len(tasks), "types": [task.type for task in tasks]}

        # Handle multi-task queries
        if len(tasks) > 1:
            return self._execute_multi_tasks(tasks, filename, schema_info, log_entry, start_time)

        # Handle single task queries
        return self._execute_single_task(
            user_query, filename, schema_info, log_entry, start_time
        )

    def _execute_single_task(
        self,
        user_query: str,
        filename: str,
        schema_info: Dict[str, Any],
        log_entry: Dict[str, Any],
        start_time: float,
    ) -> Dict[str, Any]:
        """Execute a single task query"""
        # Translate with Claude
        translation_start = time()
        try:
            polars_code = self.claude_service.translate_to_polars(
                user_query, filename, schema_info
            )
            log_entry["translation"] = {
                "success": True,
                "duration_ms": round((time() - translation_start) * 1000, 2),
                "polars_code": polars_code,
            }
        except HTTPException as e:
            # Handle refusals
            if "refusée" in str(e.detail).lower() or "refus" in str(e.detail).lower():
                log_entry.update(
                    {
                        "status": "refused",
                        "error_type": "query_refused",
                        "error_message": str(e.detail),
                        "translation": {
                            "success": False,
                            "refused": True,
                            "duration_ms": round((time() - translation_start) * 1000, 2),
                        },
                        "duration_ms": round((time() - start_time) * 1000, 2),
                    }
                )
                log_query(log_entry)
                return {
                    "error": "query_refused",
                    "message": str(e.detail),
                    "suggestion": "Veuillez reformuler votre demande pour qu'elle concerne la manipulation de données du fichier Parquet.",
                }
            raise

        # Validate code
        validation_start = time()
        validation_result = validate_polars_code(polars_code)
        log_entry["validation"] = {
            "valid": validation_result["valid"],
            "duration_ms": round((time() - validation_start) * 1000, 2),
        }

        if not validation_result["valid"]:
            log_entry.update(
                {
                    "status": "error",
                    "error_type": "invalid_code",
                    "error_message": validation_result.get("error", "Code invalide"),
                    "duration_ms": round((time() - start_time) * 1000, 2),
                }
            )
            log_query(log_entry)
            return {
                "error": "invalid_code",
                "message": f"Le code généré n'est pas valide : {validation_result['error']}",
                "suggestion": "Pouvez-vous reformuler votre demande ?",
                "generated_code": polars_code,
            }

        # Validate columns
        columns_validation_start = time()
        available_columns = [col["name"] for col in schema_info["columns"]]
        columns_validation = validate_columns_in_code(polars_code, available_columns)
        log_entry["columns_validation"] = {
            "valid": columns_validation["valid"],
            "duration_ms": round((time() - columns_validation_start) * 1000, 2),
        }

        if not columns_validation["valid"]:
            log_entry.update(
                {
                    "status": "error",
                    "error_type": "missing_columns",
                    "error_message": columns_validation.get("error", "Colonnes inexistantes"),
                    "missing_columns": columns_validation.get("missing_columns", []),
                    "duration_ms": round((time() - start_time) * 1000, 2),
                }
            )
            log_query(log_entry)
            return {
                "error": "missing_columns",
                "message": columns_validation["error"],
                "suggestion": f"Colonnes disponibles : {', '.join(available_columns[:20])}{'...' if len(available_columns) > 20 else ''}",
                "missing_columns": columns_validation.get("missing_columns", []),
                "generated_code": polars_code,
            }

        # Check scope (security)
        scope_check_start = time()
        is_valid_scope = is_valid_polars_scope(polars_code)
        log_entry["scope_check"] = {
            "valid": is_valid_scope,
            "duration_ms": round((time() - scope_check_start) * 1000, 2),
        }

        if not is_valid_scope:
            log_entry.update(
                {
                    "status": "error",
                    "error_type": "out_of_scope",
                    "error_message": "Code hors scope Polars",
                    "duration_ms": round((time() - start_time) * 1000, 2),
                }
            )
            log_query(log_entry)
            return {
                "error": "out_of_scope",
                "message": "Votre demande sort du scope de Polars. Veuillez préciser une action de manipulation de données (filtrage, tri, agrégation, jointure, etc.)",
                "generated_code": polars_code,
            }

        # Execute securely
        execution_start = time()
        try:
            result = self._execute_safe_polars(polars_code, filename)
            log_entry.update(
                {
                    "status": "success",
                    "execution": {
                        "success": True,
                        "duration_ms": round((time() - execution_start) * 1000, 2),
                        "result_rows": result["total_rows"],
                        "result_columns": result["columns"],
                        "limited": result.get("limited", False),
                    },
                    "duration_ms": round((time() - start_time) * 1000, 2),
                }
            )
            log_query(log_entry)

            return {
                "success": True,
                "data": result["data"],
                "columns": result["columns"],
                "total_rows": result["total_rows"],
                "limited": result.get("limited", False),
                "polars_code": polars_code,
            }
        except Exception as e:
            log_entry.update(
                {
                    "status": "error",
                    "error_type": "execution_error",
                    "error_message": str(e),
                    "execution": {
                        "success": False,
                        "duration_ms": round((time() - execution_start) * 1000, 2),
                    },
                    "duration_ms": round((time() - start_time) * 1000, 2),
                }
            )
            log_query(log_entry)
            return {"error": "execution_error", "message": str(e), "polars_code": polars_code}

    def _execute_multi_tasks(
        self,
        tasks: List[Task],
        filename: str,
        schema_info: Dict[str, Any],
        log_entry: Dict[str, Any],
        start_time: float,
    ) -> Dict[str, Any]:
        """Execute multiple tasks sequentially"""
        # Validate dependencies
        available_columns = [col["name"] for col in schema_info["columns"]]
        is_valid, error_msg = self.task_parser.validate_dependencies(tasks, available_columns)

        if not is_valid:
            log_entry.update(
                {
                    "status": "error",
                    "error_type": "dependency_error",
                    "error_message": error_msg,
                    "duration_ms": round((time() - start_time) * 1000, 2),
                }
            )
            log_query(log_entry)
            return {
                "error": "dependency_error",
                "message": error_msg,
                "suggestion": "Vérifiez que toutes les colonnes sources existent dans le dataset.",
            }

        # Execute tasks sequentially
        try:
            result = self._execute_tasks_sequentially(tasks, filename, schema_info)
            log_entry.update(
                {
                    "status": "success",
                    "result_rows": result["total_rows"],
                    "result_columns": result["columns"],
                    "tasks_executed": result.get("tasks_executed", []),
                    "duration_ms": round((time() - start_time) * 1000, 2),
                }
            )
            log_query(log_entry)
            return {
                "success": True,
                "data": result["data"],
                "columns": result["columns"],
                "total_rows": result["total_rows"],
                "limited": result["limited"],
                "tasks_executed": result.get("tasks_executed", []),
            }
        except Exception as e:
            log_entry.update(
                {
                    "status": "error",
                    "error_type": "execution_error",
                    "error_message": str(e),
                    "duration_ms": round((time() - start_time) * 1000, 2),
                }
            )
            log_query(log_entry)
            raise HTTPException(
                status_code=500, detail=f"Erreur lors de l'exécution : {str(e)}"
            )

    def _execute_tasks_sequentially(
        self, tasks: List[Task], filename: str, schema_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a list of tasks sequentially by chaining results"""
        df = self.parquet_service.load_dataframe(filename)
        task_results = []

        for task in tasks:
            task_start = time()

            # Generate code for this task
            code = self._generate_code_for_task(task, schema_info)

            # If direct generation impossible, use Claude
            if code is None:
                try:
                    code = self.claude_service.translate_to_polars(
                        user_query=task.operation or f"Tâche {task.type}",
                        filename=filename,
                        schema_info=schema_info,
                    )
                except Exception as e:
                    raise HTTPException(
                        status_code=500,
                        detail=f"Erreur lors de la génération du code pour la tâche {task.id} ({task.type}): {str(e)}",
                    )

            # Execute code on current DataFrame
            try:
                local_vars = {"df": df, "pl": pl}
                exec(code, {"pl": pl}, local_vars)
                df = local_vars["df"]

                task_results.append(
                    {
                        "task_id": task.id,
                        "type": task.type,
                        "code": code,
                        "success": True,
                        "duration_ms": round((time() - task_start) * 1000, 2),
                        "result_rows": len(df),
                    }
                )
            except Exception as e:
                task_results.append(
                    {
                        "task_id": task.id,
                        "type": task.type,
                        "code": code,
                        "success": False,
                        "error": str(e),
                        "duration_ms": round((time() - task_start) * 1000, 2),
                    }
                )
                raise HTTPException(
                    status_code=500,
                    detail=f"Erreur lors de l'exécution de la tâche {task.id} ({task.type}): {str(e)}",
                )

        # Convert final DataFrame to response format
        max_rows = config.MAX_RESULT_ROWS
        total_rows = len(df)
        limited = total_rows > max_rows
        if limited:
            df = df.head(max_rows)

        return {
            "data": df.to_dicts(),
            "columns": df.columns,
            "total_rows": total_rows,
            "limited": limited,
            "tasks_executed": task_results,
        }

    def _generate_code_for_task(self, task: Task, schema_info: Dict[str, Any]) -> str:
        """Generate Polars code for a specific task. Returns None if Claude is needed."""
        if task.type == "copy":
            return f'df = df.with_columns(pl.col("{task.source}").alias("{task.target}"))'

        elif task.type == "extract":
            pattern = task.transformation.get("pattern", r"(.+)")
            return f'df = df.with_columns(pl.col("{task.source}").str.extract(r"{pattern}").alias("{task.target}"))'

        elif task.type == "format":
            format_type = task.transformation.get("format_type")
            if format_type == "phone_fr":
                return f'df = df.with_columns(pl.col("{task.source}").str.replace_all(r"^0", "+33 ").str.replace_all(r"(\\d{{2}})", r"\\1 ").alias("{task.target}"))'
            return f'df = df.with_columns(pl.col("{task.source}").alias("{task.target}"))'

        elif task.type == "count":
            if not task.transformation.get("filter"):
                return 'df = df.select(pl.len().alias("count"))'

        # For other types, use Claude
        return None

    def _execute_safe_polars(self, code: str, filename: str) -> Dict[str, Any]:
        """Execute Polars code securely"""
        # Create secure execution environment
        safe_globals = {
            "pl": pl,
            "__builtins__": {
                "len": len,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool,
                "list": list,
                "dict": dict,
                "range": range,
            },
        }

        safe_locals = {}

        # Load DataFrame
        df = self.parquet_service.load_dataframe(filename)
        safe_locals["df"] = df

        # Execute code
        try:
            exec(code, safe_globals, safe_locals)

            # Get result (must be a DataFrame)
            result_df = safe_locals.get("df")

            # If result is not a DataFrame, try to convert
            if not isinstance(result_df, pl.DataFrame):
                if isinstance(result_df, (int, float, str, bool)):
                    result_df = pl.DataFrame({"result": [result_df]})
                else:
                    raise ValueError(
                        f"Le résultat doit être un DataFrame Polars, mais c'est un {type(result_df).__name__}. Assurez-vous que le code termine par 'df = ...' et retourne un DataFrame."
                    )

            # Limit number of rows returned
            max_rows = config.MAX_RESULT_ROWS
            total_rows = len(result_df)
            limited = total_rows > max_rows
            if limited:
                result_df = result_df.head(max_rows)

            return {
                "data": result_df.to_dicts(),
                "columns": result_df.columns,
                "total_rows": total_rows,
                "limited": limited,
            }

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Erreur lors de l'exécution : {str(e)}")
