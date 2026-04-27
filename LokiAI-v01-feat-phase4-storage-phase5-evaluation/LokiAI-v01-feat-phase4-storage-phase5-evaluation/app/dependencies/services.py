from __future__ import annotations

from fastapi import Depends, Request

from app.services.checkpoints import CheckpointService
from app.services.container import ServiceContainer
from app.services.datasets import DatasetService
from app.services.evaluations import EvaluationService
from app.services.inference import InferenceService
from app.services.job_manager import JobManager
from app.services.projects import ProjectService
from app.services.settings_service import SettingsService
from app.services.storage_service import StorageService
from app.services.websocket_manager import WebSocketManager


async def get_service_container(request: Request) -> ServiceContainer:
    return request.app.state.services


async def get_project_service(services: ServiceContainer = Depends(get_service_container)) -> ProjectService:
    return ProjectService(services)


async def get_dataset_service(services: ServiceContainer = Depends(get_service_container)) -> DatasetService:
    return DatasetService(services)


async def get_storage_service(services: ServiceContainer = Depends(get_service_container)) -> StorageService:
    return services.storage_service


async def get_job_manager(services: ServiceContainer = Depends(get_service_container)) -> JobManager:
    return services.job_manager


async def get_checkpoint_service(services: ServiceContainer = Depends(get_service_container)) -> CheckpointService:
    return services.checkpoint_service


async def get_websocket_manager(services: ServiceContainer = Depends(get_service_container)) -> WebSocketManager:
    return services.websocket_manager


async def get_inference_service(services: ServiceContainer = Depends(get_service_container)) -> InferenceService:
    return services.inference_service


async def get_evaluation_service(services: ServiceContainer = Depends(get_service_container)) -> EvaluationService:
    return EvaluationService(services)


async def get_settings_service(services: ServiceContainer = Depends(get_service_container)) -> SettingsService:
    return SettingsService(services)
