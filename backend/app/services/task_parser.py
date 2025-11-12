"""Task parsing service"""

import re
from typing import List, Optional, Tuple
from ..models.tasks import Task


class TaskParser:
    """Service for parsing user queries into tasks"""

    @staticmethod
    def parse_query(user_query: str) -> List[Task]:
        """
        Parse a user query to identify tasks to execute.
        Always returns a list of tasks, even if just one.
        """
        tasks = []
        query_lower = user_query.lower()

        # Detect multi-column task patterns
        column_pattern = r"colonne\s+([A-Z])\s*[:]"
        column_matches = list(re.finditer(column_pattern, user_query, re.IGNORECASE))

        if column_matches:
            # Multi-column query: split by column
            for i, match in enumerate(column_matches):
                col_letter = match.group(1)
                start_pos = match.end()
                end_pos = (
                    column_matches[i + 1].start()
                    if i + 1 < len(column_matches)
                    else len(user_query)
                )
                col_instruction = user_query[start_pos:end_pos].strip()

                task = TaskParser._parse_column_task(col_letter, col_instruction, i + 1)
                if task:
                    tasks.append(task)
        else:
            # Simple query: analyze operation type
            task = TaskParser._parse_simple_task(user_query, 1)
            if task:
                tasks.append(task)

        # If no task detected, create a generic task
        if not tasks:
            tasks.append(Task(id=1, type="unknown", operation=user_query))

        return tasks

    @staticmethod
    def _parse_column_task(
        col_letter: str, instruction: str, task_id: int
    ) -> Optional[Task]:
        """Parse an instruction for a specific column"""
        instruction_lower = instruction.lower()

        # Detect operation type
        if "importer" in instruction_lower or "copier" in instruction_lower:
            source_match = re.search(
                r"(?:depuis|de|colonne)\s+([A-Z]{1,2}|[\w_]+)", instruction, re.IGNORECASE
            )
            source_col = source_match.group(1) if source_match else None
            return Task(
                id=task_id,
                type="copy",
                target=f"Colonne_{col_letter}",
                source=source_col,
                operation=instruction,
            )

        elif "extraire" in instruction_lower:
            source_match = re.search(
                r"(?:de|depuis|colonne)\s+([A-Z]{1,2}|[\w_]+)", instruction, re.IGNORECASE
            )
            source_col = source_match.group(1) if source_match else None
            extract_pattern = None
            if "code postal" in instruction_lower or "5 chiffres" in instruction_lower:
                extract_pattern = r"(\d{5})"
            elif "ville" in instruction_lower:
                extract_pattern = r"(\d{5})\s+(.+?)(?:\s|$)"

            return Task(
                id=task_id,
                type="extract",
                target=f"Colonne_{col_letter}",
                source=source_col,
                operation=instruction,
                transformation={"pattern": extract_pattern},
            )

        elif "formater" in instruction_lower or "format" in instruction_lower:
            source_match = re.search(
                r"(?:la|le|colonne)\s+([A-Z]{1,2}|[\w_]+)", instruction, re.IGNORECASE
            )
            source_col = source_match.group(1) if source_match else None
            format_type = None
            if (
                "+33" in instruction
                or "téléphone" in instruction_lower
                or "phone" in instruction_lower
            ):
                format_type = "phone_fr"

            return Task(
                id=task_id,
                type="format",
                target=f"Colonne_{col_letter}",
                source=source_col,
                operation=instruction,
                transformation={"format_type": format_type},
            )

        elif "affecter" in instruction_lower or "en fonction" in instruction_lower:
            source_match = re.search(
                r"(?:du|de|colonne)\s+([A-Z]{1,2}|[\w_]+)", instruction, re.IGNORECASE
            )
            source_col = source_match.group(1) if source_match else None
            return Task(
                id=task_id,
                type="map",
                target=f"Colonne_{col_letter}",
                source=source_col,
                operation=instruction,
                transformation={"mapping": "table"},
            )

        return None

    @staticmethod
    def _parse_simple_task(query: str, task_id: int) -> Optional[Task]:
        """Parse a simple query into a task"""
        query_lower = query.lower()

        # Count
        if "combien" in query_lower or "nombre" in query_lower or "count" in query_lower:
            filter_val = None
            if "de" in query_lower:
                parts = query_lower.split("de", 1)
                if len(parts) > 1:
                    filter_val = parts[1].strip()

            return Task(
                id=task_id, type="count", operation=query, transformation={"filter": filter_val}
            )

        # Filter
        elif any(
            word in query_lower
            for word in ["filtre", "filter", "sélectionne", "sélectionner"]
        ):
            return Task(id=task_id, type="filter", operation=query)

        # Aggregation
        elif any(
            word in query_lower for word in ["somme", "moyenne", "min", "max", "sum", "mean"]
        ):
            return Task(id=task_id, type="aggregate", operation=query)

        # Group by
        elif "groupe" in query_lower or "group" in query_lower:
            return Task(id=task_id, type="group_by", operation=query)

        # Select
        elif "affiche" in query_lower or "montre" in query_lower or "select" in query_lower:
            return Task(id=task_id, type="select", operation=query)

        return None

    @staticmethod
    def validate_dependencies(
        tasks: List[Task], available_columns: List[str]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate that all task dependencies are satisfied.
        Returns (is_valid, error_message)
        """
        created_columns = set(available_columns)

        for task in tasks:
            # Check source columns
            if task.source:
                source_cols = TaskParser._extract_column_names(task.source)
                for col in source_cols:
                    if col not in created_columns and col not in available_columns:
                        return (
                            False,
                            f"Colonne source '{col}' n'existe pas pour la tâche {task.id}",
                        )

            # Add target column to created columns
            if task.target:
                created_columns.add(task.target)

        return True, None

    @staticmethod
    def _extract_column_names(text: str) -> List[str]:
        """Extract column names from text"""
        patterns = [
            r"\b([A-Z]{1,2})\b",  # Capital letters (AX, BF)
            r"\b([a-z_]+)\b",  # Column names (gmaps_businessName)
        ]
        columns = set()
        for pattern in patterns:
            matches = re.findall(pattern, text)
            columns.update(matches)
        return list(columns)
