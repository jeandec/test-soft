"""Security utilities"""

import re


def is_valid_polars_scope(code: str) -> bool:
    """Check that code only performs authorized Polars operations"""
    # Forbidden patterns
    forbidden_patterns = [
        r"import\s+os",
        r"import\s+sys",
        r"import\s+subprocess",
        r"__import__",
        r"eval\(",
        r"exec\(",
        r"open\(",
        r"file\(",
        r"\.write\(",
        r"\.save\(",
        r"requests\.",
        r"urllib\.",
        r"socket\.",
    ]

    for pattern in forbidden_patterns:
        if re.search(pattern, code, re.IGNORECASE):
            return False

    return True
