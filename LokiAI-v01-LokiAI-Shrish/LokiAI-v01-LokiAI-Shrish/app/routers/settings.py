from __future__ import annotations

from fastapi import APIRouter, Depends

from app.dependencies.auth import CurrentUser, get_current_user
from app.dependencies.services import get_settings_service
from app.schemas.settings import UserSettingsResponse, UserSettingsUpdateRequest
from app.services.settings_service import SettingsService

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=UserSettingsResponse)
async def get_settings(
    current_user: CurrentUser = Depends(get_current_user),
    settings_service: SettingsService = Depends(get_settings_service),
) -> UserSettingsResponse:
    settings = settings_service.get_settings_for_user(current_user.user_id)
    return UserSettingsResponse.model_validate(settings.model_dump())


@router.put("", response_model=UserSettingsResponse)
async def update_settings(
    request: UserSettingsUpdateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    settings_service: SettingsService = Depends(get_settings_service),
) -> UserSettingsResponse:
    updates = {field_name: getattr(request, field_name) for field_name in request.model_fields_set}
    settings = settings_service.update_settings_for_user(user_id=current_user.user_id, updates=updates)
    return UserSettingsResponse.model_validate(settings.model_dump())
