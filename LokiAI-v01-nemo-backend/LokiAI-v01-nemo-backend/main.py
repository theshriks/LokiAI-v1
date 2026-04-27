import sys
import os
import logging
from pathlib import Path
from datetime import datetime

# Add NeMo to Python path
nemo_path = Path(__file__).parent.parent / "NeMo-main" / "NeMo-main"
if nemo_path.exists():
    sys.path.insert(0, str(nemo_path))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from config import settings as app_settings
from routers import health, gpu
from exceptions import (
    NeMoUIException,
    FilesystemError,
    APIKeyError,
    JobExecutionError,
    ConfigurationError,
    CheckpointError,
    DownloadError,
    AuthenticationError,
    NetworkError,
    SystemCommandError
)

# Configure logging
log_dir = Path("/logs")
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(log_dir / "backend.log"),
    ],
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="NeMo UI Backend",
    description="Backend API for NVIDIA NeMo Developer Hub",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gzip compression middleware
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Include routers
app.include_router(health.router, tags=["health"])
app.include_router(gpu.router, tags=["gpu"])

# Import and include system commands router
from routers import system_commands
app.include_router(system_commands.router, tags=["system"])

# Import and include models router
from routers import models
app.include_router(models.router, tags=["models"])

# Import and include training router
from routers import training
app.include_router(training.router, tags=["training"])

# Import and include inference router
from routers import inference
app.include_router(inference.router, tags=["inference"])

# Import and include new Phase 5 routers
from routers import checkpoints, settings, system, jobs
app.include_router(checkpoints.router, tags=["checkpoints"])
app.include_router(settings.router, tags=["settings"])
app.include_router(system.router, tags=["system"])
app.include_router(jobs.router, tags=["jobs"])


# Exception handlers
@app.exception_handler(AuthenticationError)
async def authentication_exception_handler(request: Request, exc: AuthenticationError):
    """Handle authentication errors (401)."""
    logger.error(f"AuthenticationError: {exc.message}", extra=exc.details)
    return JSONResponse(
        status_code=401,
        content={
            "error": {
                "type": exc.__class__.__name__,
                "message": exc.message,
                "details": exc.details,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }
    )


@app.exception_handler(FilesystemError)
async def filesystem_exception_handler(request: Request, exc: FilesystemError):
    """Handle filesystem errors (500)."""
    logger.error(f"FilesystemError: {exc.message}", extra=exc.details)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "type": exc.__class__.__name__,
                "message": exc.message,
                "details": exc.details,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }
    )


@app.exception_handler(NetworkError)
async def network_exception_handler(request: Request, exc: NetworkError):
    """Handle network errors (503)."""
    logger.error(f"NetworkError: {exc.message}", extra=exc.details)
    return JSONResponse(
        status_code=503,
        content={
            "error": {
                "type": exc.__class__.__name__,
                "message": exc.message,
                "details": exc.details,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }
    )


@app.exception_handler(ConfigurationError)
async def configuration_exception_handler(request: Request, exc: ConfigurationError):
    """Handle configuration errors (400)."""
    logger.error(f"ConfigurationError: {exc.message}", extra=exc.details)
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "type": exc.__class__.__name__,
                "message": exc.message,
                "details": exc.details,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }
    )


@app.exception_handler(NeMoUIException)
async def nemo_ui_exception_handler(request: Request, exc: NeMoUIException):
    """Handle custom NeMo UI exceptions (400)."""
    logger.error(f"{exc.__class__.__name__}: {exc.message}", extra=exc.details)
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "type": exc.__class__.__name__,
                "message": exc.message,
                "details": exc.details,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.exception("Unhandled exception", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "type": "InternalServerError",
                "message": "An unexpected error occurred",
                "timestamp": datetime.utcnow().isoformat() + "Z"
            }
        }
    )


@app.get("/")
async def root():
    return {"message": "NeMo UI Backend", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=app_settings.host, port=app_settings.port)