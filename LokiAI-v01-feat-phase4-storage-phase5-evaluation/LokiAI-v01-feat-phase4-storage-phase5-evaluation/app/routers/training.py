from __future__ import annotations

from datetime import datetime, timezone
from json import JSONDecodeError

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status

from app.core.exceptions import AuthorizationError, ConflictError, ResourceNotFoundError, ValidationError
from app.dependencies.auth import CurrentUser, get_current_user, get_current_user_from_websocket
from app.dependencies.services import get_job_manager
from app.schemas.training import (
    TrainingJobCreateRequest,
    TrainingJobFailureRequest,
    TrainingJobProgressRequest,
    TrainingJobResponse,
)
from app.services.job_manager import JobManager

router = APIRouter(prefix="/training", tags=["training"])


@router.post("/jobs", response_model=TrainingJobResponse, status_code=status.HTTP_201_CREATED)
async def create_training_job(
    request: TrainingJobCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    job_manager: JobManager = Depends(get_job_manager),
) -> TrainingJobResponse:
    try:
        job = await job_manager.create_job(project_id=request.project_id, created_by=current_user.user_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return TrainingJobResponse.model_validate(job.model_dump())


@router.get("/jobs", response_model=list[TrainingJobResponse])
async def list_training_jobs(
    project_id: str | None = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    job_manager: JobManager = Depends(get_job_manager),
) -> list[TrainingJobResponse]:
    try:
        jobs = job_manager.list_jobs(actor_user_id=current_user.user_id, project_id=project_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return [TrainingJobResponse.model_validate(job.model_dump()) for job in jobs]


@router.get("/jobs/{job_id}", response_model=TrainingJobResponse)
async def get_training_job(
    job_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    job_manager: JobManager = Depends(get_job_manager),
) -> TrainingJobResponse:
    try:
        job = job_manager.get_job_status(job_id=job_id, actor_user_id=current_user.user_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return TrainingJobResponse.model_validate(job.model_dump())


@router.post("/jobs/{job_id}/progress", response_model=TrainingJobResponse)
async def update_training_job_progress(
    job_id: str,
    request: TrainingJobProgressRequest,
    current_user: CurrentUser = Depends(get_current_user),
    job_manager: JobManager = Depends(get_job_manager),
) -> TrainingJobResponse:
    try:
        job = await job_manager.update_job_progress(
            job_id=job_id,
            actor_user_id=current_user.user_id,
            step=request.step,
            details=request.details,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return TrainingJobResponse.model_validate(job.model_dump())


@router.post("/jobs/{job_id}/complete", response_model=TrainingJobResponse)
async def complete_training_job(
    job_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    job_manager: JobManager = Depends(get_job_manager),
) -> TrainingJobResponse:
    try:
        job = await job_manager.complete_job(job_id=job_id, actor_user_id=current_user.user_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return TrainingJobResponse.model_validate(job.model_dump())


@router.post("/jobs/{job_id}/fail", response_model=TrainingJobResponse)
async def fail_training_job(
    job_id: str,
    request: TrainingJobFailureRequest,
    current_user: CurrentUser = Depends(get_current_user),
    job_manager: JobManager = Depends(get_job_manager),
) -> TrainingJobResponse:
    try:
        job = await job_manager.fail_job(
            job_id=job_id,
            actor_user_id=current_user.user_id,
            error_message=request.error_message,
        )
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return TrainingJobResponse.model_validate(job.model_dump())


@router.websocket("/ws")
async def training_websocket(websocket: WebSocket) -> None:
    try:
        current_user = get_current_user_from_websocket(websocket)
    except HTTPException:
        await websocket.close(code=1008)
        return

    services = websocket.app.state.services
    manager = services.websocket_manager
    job_manager = services.job_manager
    await manager.connect(websocket)

    try:
        await websocket.send_json(
            {
                "type": "connection.ready",
                "job_id": None,
                "data": {"user_id": current_user.user_id},
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        while True:
            try:
                message = await websocket.receive_json()
            except JSONDecodeError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "job_id": None,
                        "data": {"message": "Malformed JSON message."},
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                )
                continue

            if not isinstance(message, dict):
                await websocket.send_json(
                    {
                        "type": "error",
                        "job_id": None,
                        "data": {"message": "Message payload must be a JSON object."},
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                )
                continue

            action = message.get("action")
            job_id = message.get("job_id")
            if action not in {"subscribe", "unsubscribe"}:
                await websocket.send_json(
                    {
                        "type": "error",
                        "job_id": job_id,
                        "data": {"message": "Unsupported action."},
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                )
                continue
            if not isinstance(job_id, str) or not job_id.strip():
                await websocket.send_json(
                    {
                        "type": "error",
                        "job_id": None,
                        "data": {"message": "job_id must be a non-empty string."},
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                )
                continue
            job_id = job_id.strip()

            if action == "subscribe":
                try:
                    job_manager.get_job_status(job_id=job_id, actor_user_id=current_user.user_id)
                except ResourceNotFoundError:
                    await websocket.send_json(
                        {
                            "type": "error",
                            "job_id": job_id,
                            "data": {"message": "Training job not found."},
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        }
                    )
                    continue
                except AuthorizationError:
                    await websocket.send_json(
                        {
                            "type": "error",
                            "job_id": job_id,
                            "data": {"message": "You do not have access to this training job."},
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        }
                    )
                    continue

                await manager.subscribe(websocket, job_id)
                await websocket.send_json(
                    {
                        "type": "subscription.confirmed",
                        "job_id": job_id,
                        "data": {"subscribed": True},
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                )
                continue

            await manager.unsubscribe(websocket, job_id)
            await websocket.send_json(
                {
                    "type": "subscription.removed",
                    "job_id": job_id,
                    "data": {"subscribed": False},
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(websocket)
