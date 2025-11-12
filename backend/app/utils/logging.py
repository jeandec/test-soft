"""Logging utilities"""

import json
import logging
from time import time
from typing import Dict, Any
from ..config import config


# Logger for queries (JSONL format for easy analysis)
queries_logger = logging.getLogger("queries")


def setup_logging():
    """Setup logging configuration"""
    config.init_directories()

    queries_logger.setLevel(logging.INFO)
    handler = logging.FileHandler(config.QUERIES_LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    queries_logger.addHandler(handler)
    queries_logger.propagate = False


def log_query(log_entry: Dict[str, Any]):
    """Log a query entry in JSONL format"""
    queries_logger.info(json.dumps(log_entry, ensure_ascii=False))
