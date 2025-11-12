"""Main FastAPI application"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import config
from .routes import files_router, queries_router
from .utils.logging import setup_logging


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    # Initialize directories and logging
    config.init_directories()
    setup_logging()

    # Create app
    app = FastAPI(title=config.API_TITLE, version=config.API_VERSION)

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    app.include_router(files_router)
    app.include_router(queries_router)

    # Root endpoint
    @app.get("/")
    def root():
        return {"message": f"{config.API_TITLE} v{config.API_VERSION}"}

    return app


app = create_app()
