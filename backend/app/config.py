"""Application configuration"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration"""

    # API Configuration
    API_TITLE = "Parquet Viewer API"
    API_VERSION = "1.0.0"
    HOST = "0.0.0.0"
    PORT = 8000

    # CORS Configuration
    CORS_ORIGINS = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    # File paths
    BASE_DIR = Path(__file__).parent.parent
    PARQUET_DIR = BASE_DIR.parent / "parquet"
    LOGS_DIR = BASE_DIR / "logs"

    # Logging
    QUERIES_LOG_FILE = LOGS_DIR / "queries.jsonl"

    # Claude API
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    CLAUDE_MODELS = [
        "claude-3-5-sonnet-20241022",
        "claude-3-5-sonnet-20240620",
        "claude-3-sonnet-20240229",
        "claude-3-opus-20240229",
        "claude-3-haiku-20240307",
    ]

    # Query execution
    MAX_RESULT_ROWS = 1000
    DEFAULT_PAGE_SIZE = 100

    @classmethod
    def init_directories(cls):
        """Initialize required directories"""
        cls.PARQUET_DIR.mkdir(exist_ok=True)
        cls.LOGS_DIR.mkdir(exist_ok=True)


config = Config()
