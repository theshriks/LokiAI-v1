"""Settings management API endpoints."""
from fastapi import APIRouter, HTTPException
from pathlib import Path
from pydantic import BaseModel

from models.settings import Settings, PathValidation, VerificationResult
from services.settings_service import SettingsService
from exceptions import FilesystemError, ConfigurationError, APIKeyError
from config import settings as app_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])

# Path to .env file
ENV_FILE_PATH = Path(app_settings.env_file_path if hasattr(app_settings, 'env_file_path') else ".env")


class SettingUpdate(BaseModel):
    """Request model for updating a single setting."""
    key: str
    value: str | bool | int


class PathValidationRequest(BaseModel):
    """Request model for path validation."""
    path: str


class APIKeyVerificationRequest(BaseModel):
    """Request model for API key verification."""
    service: str
    api_key: str


@router.get("", response_model=Settings)
async def get_settings():
    """
    Load all settings from .env file.
    
    Returns:
        Settings object with all configuration values
        
    Raises:
        HTTPException: If settings cannot be loaded
    """
    try:
        settings = SettingsService.load_settings(ENV_FILE_PATH)
        return settings
    except (FilesystemError, ConfigurationError) as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("", response_model=Settings)
async def update_setting(update: SettingUpdate):
    """
    Update a single setting and persist to .env file.
    
    Args:
        update: SettingUpdate with key and value
        
    Returns:
        Complete updated Settings object
        
    Raises:
        HTTPException: If setting update fails
    """
    try:
        # Load current settings
        current_settings = SettingsService.load_settings(ENV_FILE_PATH)
        
        # Map key to Settings field name
        key_mapping = {
            "ngc_api_key": "ngc_api_key",
            "huggingface_token": "huggingface_token",
            "wandb_api_key": "wandb_api_key",
            "checkpoint_dir": "checkpoint_dir",
            "log_dir": "log_dir",
            "enable_gpu": "enable_gpu",
            "max_concurrent_jobs": "max_concurrent_jobs"
        }
        
        field_name = key_mapping.get(update.key)
        if not field_name:
            raise HTTPException(status_code=400, detail=f"Unknown setting key: {update.key}")
        
        # Update the setting
        setattr(current_settings, field_name, update.value)
        
        # Validate the updated settings
        # Pydantic will validate on model creation
        try:
            validated_settings = Settings(**current_settings.dict())
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid setting value: {str(e)}")
        
        # Persist to .env file
        SettingsService.save_settings(validated_settings, ENV_FILE_PATH)
        
        return validated_settings
        
    except (FilesystemError, ConfigurationError) as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/validate-path", response_model=PathValidation)
async def validate_path(request: PathValidationRequest):
    """
    Validate filesystem path and check permissions.
    
    Args:
        request: PathValidationRequest with path to validate
        
    Returns:
        PathValidation with exists, readable, writable, can_create flags
    """
    path = Path(request.path)
    validation = SettingsService.validate_path(path)
    return validation


@router.post("/verify-api-key", response_model=VerificationResult)
async def verify_api_key(request: APIKeyVerificationRequest):
    """
    Verify API key by making real API call to external service.
    
    Args:
        request: APIKeyVerificationRequest with service name and API key
        
    Returns:
        VerificationResult with valid flag and username or error
        
    Raises:
        HTTPException: If verification fails due to API issues
    """
    try:
        result = await SettingsService.verify_api_key(request.service, request.api_key)
        return result
    except APIKeyError as e:
        raise HTTPException(status_code=500, detail=str(e))
