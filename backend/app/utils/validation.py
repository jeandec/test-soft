"""Code validation utilities"""

import ast
import re
from typing import Dict, Any, List


def validate_polars_code(code: str) -> Dict[str, Any]:
    """Validate that generated code is valid Python and uses Polars"""
    try:
        # Check it's valid Python
        ast.parse(code)

        # Check it contains Polars operations
        polars_keywords = [
            "pl.",
            "df.",
            "filter",
            "select",
            "sort",
            "group_by",
            "agg",
            "join",
            "with_columns",
            "lazy",
            "collect",
        ]

        has_polars = any(keyword in code for keyword in polars_keywords)

        if not has_polars:
            return {"valid": False, "error": "Le code ne contient pas d'opérations Polars"}

        # Check that code reassigns df (to avoid scalars)
        code_no_spaces = code.replace(" ", "").replace("\n", "")
        if "df=" not in code_no_spaces and "df=" not in code:
            return {
                "valid": False,
                "error": "Le code doit terminer par une assignation 'df = ...' pour retourner un DataFrame. Les opérations qui retournent un scalaire (comme .count()) doivent utiliser .select() ou .agg() pour créer un DataFrame.",
            }

        return {"valid": True}

    except SyntaxError as e:
        return {"valid": False, "error": f"Erreur de syntaxe Python : {str(e)}"}


def validate_columns_in_code(code: str, available_columns: List[str]) -> Dict[str, Any]:
    """Check that columns referenced in code exist in the dataset"""
    referenced_columns = set()

    # Pattern 1: pl.col("column")
    matches = re.findall(r'pl\.col\(["\']([^"\']+)["\']\)', code, re.IGNORECASE)
    referenced_columns.update(matches)

    # Pattern 2: .sort("column") or sort("column")
    matches = re.findall(r'\.?sort\(["\']([^"\']+)["\']', code, re.IGNORECASE)
    referenced_columns.update(matches)

    # Pattern 3: group_by("column")
    matches = re.findall(r'group_by\(["\']([^"\']+)["\']', code, re.IGNORECASE)
    referenced_columns.update(matches)

    # Pattern 4: select(["column"]) - extract all columns in the list
    list_matches = re.findall(r"select\(\[([^\]]+)\]", code, re.IGNORECASE)
    for match in list_matches:
        cols = re.findall(r'["\']([^"\']+)["\']', match)
        referenced_columns.update(cols)

    # Pattern 5: pl.sum("column"), pl.mean("column"), etc.
    matches = re.findall(
        r'pl\.(?:sum|mean|min|max|count)\(["\']([^"\']+)["\']', code, re.IGNORECASE
    )
    referenced_columns.update(matches)

    # Filter empty values and Python keywords
    referenced_columns = {
        col
        for col in referenced_columns
        if col and col not in ["descending", "True", "False"]
    }

    # Check that all referenced columns exist
    missing_columns = [col for col in referenced_columns if col not in available_columns]

    if missing_columns:
        return {
            "valid": False,
            "error": f"Colonnes inexistantes dans le dataset : {', '.join(missing_columns)}",
            "missing_columns": missing_columns,
            "referenced_columns": list(referenced_columns),
        }

    return {"valid": True, "referenced_columns": list(referenced_columns)}
