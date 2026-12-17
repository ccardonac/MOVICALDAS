"""Composición del monolito modular y su servidor ASGI."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from movicaldas.analytics.router import router as analytics_router
from movicaldas.domain.transport import RuleViolation
from movicaldas.infrastructure.database.connection import Base, build_engine
from movicaldas.infrastructure.database.models import User
from movicaldas.infrastructure.security.credentials import ArgonCredentials
from movicaldas.presentation.api import accounts, admin, driver, operations
from movicaldas.presentation.http_security import SecurityMiddleware
from movicaldas.shared.config import Settings
from movicaldas.simulator.router import router as transport_router

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    web_dir: Path | None = None,
    initialize_database: bool | None = None,
) -> FastAPI:
    """Construye una instalación configurable y la presenta mediante ASGI."""
    config = settings or Settings.from_env()
    config.validate()
    engine = build_engine(config.database_url)
    if initialize_database is None:
        initialize_database = engine.dialect.name == "sqlite" and config.environment != "production"

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if initialize_database:
            Base.metadata.create_all(engine)
        app.state.credentials = ArgonCredentials()
        try:
            yield
        finally:
            engine.dispose()

    api = FastAPI(
        title="MOVICALDAS API",
        description="Catálogo, simulación y administración de transporte para Caldas, Antioquia.",
        version="0.3.0b1",
        docs_url="/api/docs" if config.expose_docs else None,
        redoc_url="/api/redoc" if config.expose_docs else None,
        swagger_ui_oauth2_redirect_url="/api/docs/oauth2-redirect" if config.expose_docs else None,
        openapi_url="/openapi.json" if config.expose_docs else None,
        lifespan=lifespan,
    )
    api.state.engine = engine
    api.state.settings = config
    api.add_middleware(SecurityMiddleware, settings=config)

    @api.exception_handler(RuleViolation)
    async def rule_error(_request: Request, exc: RuleViolation) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=exc.status)

    @api.exception_handler(RequestValidationError)
    @api.exception_handler(ValidationError)
    async def input_error(
        _request: Request, exc: RequestValidationError | ValidationError
    ) -> JSONResponse:
        fields = [
            {"field": ".".join(map(str, error["loc"])), "type": error["type"]}
            for error in exc.errors()
        ]
        return JSONResponse({"detail": "Revisa los campos de la solicitud.", "fields": fields}, 422)

    @api.exception_handler(IntegrityError)
    async def constraint_error(_request: Request, _exc: IntegrityError) -> JSONResponse:
        return JSONResponse(
            {"detail": "El registro ya existe, está en uso o contiene referencias inválidas."},
            status_code=409,
        )

    @api.exception_handler(SQLAlchemyError)
    async def storage_error(_request: Request, _exc: SQLAlchemyError) -> JSONResponse:
        logger.warning("No se pudo completar una operación de base de datos.")
        return JSONResponse({"detail": "El almacenamiento no está disponible."}, status_code=503)

    @api.get("/api/health", tags=["Estado"])
    def health() -> dict[str, str]:
        with Session(engine) as db:
            db.execute(select(User.id).limit(1))
        return {"status": "ok", "database": "ready"}

    @api.get("/runtime.json", include_in_schema=False)
    @api.get("/api/v1/status", tags=["Estado"])
    def status() -> dict[str, object]:
        return {
            "mode": "connected",
            "api_version": api.version,
            "registration_enabled": True,
            "password_recovery_enabled": config.smtp_enabled,
            "public_positions_enabled": config.public_positions_enabled,
            "simulation_enabled": True,
        }

    for router in (
        accounts.router,
        admin.router,
        driver.router,
        operations.router,
        transport_router,
        analytics_router,
    ):
        api.include_router(router)

    project = Path(__file__).resolve().parents[2]
    documentation = project / "site"
    if documentation.is_dir():
        api.mount("/docs", StaticFiles(directory=documentation, html=True), name="documentation")
    public_files = web_dir or project / "web"
    if public_files.is_dir():
        api.mount("/", StaticFiles(directory=public_files, html=True), name="web")
    return api


app = create_app()
