from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.core.exceptions import StorageOperationError, UnsupportedRealShrikDBOperationError
from app.routers.checkpoints import router as checkpoints_router
from app.routers.datasets import router as datasets_router
from app.routers.evaluations import router as evaluations_router
from app.routers.inference import router as inference_router
from app.routers.projects import router as projects_router
from app.routers.settings import router as settings_router
from app.routers.training import router as training_router
from app.services.container import ServiceContainer, build_service_container


def create_app(
    settings: Settings | None = None,
    services: ServiceContainer | None = None,
) -> FastAPI:
    resolved_settings = settings or get_settings()
    resolved_services = services or build_service_container(resolved_settings)

    app = FastAPI(title=resolved_settings.app_name)
    app.state.settings = resolved_settings
    app.state.services = resolved_services

    @app.exception_handler(UnsupportedRealShrikDBOperationError)
    async def handle_unsupported_real_shrikdb_operation(
        request: Request,
        exc: UnsupportedRealShrikDBOperationError,
    ) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @app.exception_handler(StorageOperationError)
    async def handle_storage_operation_error(request: Request, exc: StorageOperationError) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": str(exc)})

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "environment": resolved_settings.environment,
            "shrikdb_mode": resolved_services.shrikdb_client.mode,
        }

    app.include_router(projects_router)
    app.include_router(datasets_router)
    app.include_router(training_router)
    app.include_router(checkpoints_router)
    app.include_router(inference_router)
    app.include_router(evaluations_router)
    app.include_router(settings_router)
    return app


app = create_app()
