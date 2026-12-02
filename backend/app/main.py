"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
import os
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from backend.app.api import admin, auth, datasets, runs, workflows
from backend.app.core.config import get_settings
from backend.app.db.session import get_engine, init_db


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Initialize database schema and local storage directories on startup."""
    get_settings().ensure_directories()
    init_db()
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    application = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="D.A.G.R — AI-Powered Intelligent Business Analytics and Predictive Workflow Automation Platform",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )

    application.include_router(auth.router, prefix="/api")
    application.include_router(datasets.router, prefix="/api")
    application.include_router(workflows.router, prefix="/api")
    application.include_router(runs.router, prefix="/api")
    application.include_router(admin.router, prefix="/api")

    @application.get("/api/health", tags=["health"])
    def health() -> dict[str, str]:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}

    return application


app = create_app()


def main() -> None:
    """Run Uvicorn development server."""
    import uvicorn

    settings = get_settings()
    port = int(os.environ.get("PORT", str(settings.PORT)))
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=port, reload=True)


if __name__ == "__main__":
    main()
