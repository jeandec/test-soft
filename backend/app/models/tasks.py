"""Task models"""

from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field


@dataclass
class Task:
    """Task structure for query transformation"""

    id: int
    type: str  # "filter", "select", "extract", "format", "map", "copy", "aggregate", "count"
    target: Optional[str] = None  # Target column or operation
    source: Optional[str] = None  # Source column
    operation: Optional[str] = None  # Operation details
    dependencies: List[str] = field(default_factory=list)  # Required columns
    transformation: Dict[str, Any] = field(default_factory=dict)  # Specific parameters


@dataclass
class TaskResult:
    """Task execution result"""

    task_id: int
    type: str
    code: str
    success: bool
    duration_ms: float
    result_rows: Optional[int] = None
    error: Optional[str] = None
