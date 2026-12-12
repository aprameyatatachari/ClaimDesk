"""FastAPI application setup and router registration."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.db import initialize_database
from app.domain import (
    CLAIM_TYPE_LABELS,
    CLAIM_TYPES,
    DOCUMENT_LABELS,
    DOCUMENT_TYPES,
    NEXT_ACTION_LABELS,
    NEXT_ACTION_TYPES,
    PART_TYPE_LABELS,
    PART_TYPES,
    REQUIRED_DOCUMENTS,
)
from app.errors import AppError
from app.routes import admin, customer, ops
from app.schemas import ConfigResponse


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API with its own settings, which makes tests isolated."""

    resolved = settings or get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        initialize_database(resolved)
        yield

    application = FastAPI(
        title="ClaimDesk API",
        version="0.1.0",
        description="Shared backend for the ClaimDesk customer and ops apps.",
        lifespan=lifespan,
    )
    application.state.settings = resolved

    @application.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @application.get("/api/health", tags=["meta"])
    def health() -> dict[str, str]:
        """Liveness probe used by Compose and the README."""

        return {"status": "ok"}

    @application.get("/api/config", tags=["meta"])
    def public_config() -> ConfigResponse:
        """Expose the demo vocabulary so the UIs do not duplicate the rules."""

        return ConfigResponse(
            demo_mode=resolved.demo_mode,
            demo_today=resolved.demo_today,
            claim_types=[
                {
                    "value": claim_type,
                    "label": CLAIM_TYPE_LABELS[claim_type],
                    "required_documents": list(REQUIRED_DOCUMENTS[claim_type]),
                }
                for claim_type in CLAIM_TYPES
            ],
            document_types=[
                {"value": value, "label": DOCUMENT_LABELS[value]} for value in DOCUMENT_TYPES
            ],
            part_types=[{"value": value, "label": PART_TYPE_LABELS[value]} for value in PART_TYPES],
            next_action_types=[
                {"value": value, "label": NEXT_ACTION_LABELS[value]} for value in NEXT_ACTION_TYPES
            ],
            max_upload_bytes=resolved.max_upload_bytes,
            max_photos_per_claim=resolved.max_photos_per_claim,
        )

    application.include_router(customer.router, prefix="/api")
    application.include_router(ops.router, prefix="/api")
    application.include_router(admin.router, prefix="/api")
    return application


app = create_app()
