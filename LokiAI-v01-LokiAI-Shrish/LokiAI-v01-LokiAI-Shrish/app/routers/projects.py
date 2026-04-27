from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.exceptions import AuthorizationError, ResourceNotFoundError
from app.dependencies.auth import CurrentUser, get_current_user
from app.dependencies.services import get_project_service
from app.schemas.projects import ProjectCreateRequest, ProjectResponse
from app.services.projects import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])


def _to_response(project_service: ProjectService, project) -> ProjectResponse:
    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        created_by=project.created_by,
        dataset_count=project_service.get_dataset_count(project.id),
        training_job_count=project_service.get_training_job_count(project.id),
    )


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    request: ProjectCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    project = project_service.create_project(
        name=request.name,
        description=request.description,
        created_by=current_user.user_id,
    )
    return _to_response(project_service, project)


@router.get("", response_model=list[ProjectResponse])
async def list_projects(
    current_user: CurrentUser = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
) -> list[ProjectResponse]:
    projects = project_service.list_projects_for_user(current_user.user_id)
    return [_to_response(project_service, project) for project in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
) -> ProjectResponse:
    try:
        project = project_service.get_project_for_user(project_id, current_user.user_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return _to_response(project_service, project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
) -> None:
    try:
        project_service.delete_project_for_user(project_id, current_user.user_id)
    except ResourceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
