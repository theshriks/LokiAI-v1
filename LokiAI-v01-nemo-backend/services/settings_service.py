"""Service for managing application settings persistence."""
from pathlib import Path
from typing import Optional
import os
import tempfile
import shutil
import httpx
import asyncio
from dotenv import dotenv_values, set_key

from models.settings import Settings, PathValidation, VerificationResult
from exceptions import FilesystemError, ConfigurationError, APIKeyError


class SettingsService:
    """Manages loading and saving settings to .env file."""
    
    # Default values for settings
    DEFAULT_SETTINGS = {
        "NGC_API_KEY": "",
        "HUGGINGFACE_TOKEN": "",
        "WANDB_API_KEY": "",
        "CHECKPOINT_DIR": "/checkpoints",
        "LOG_DIR": "/logs",
        "ENABLE_GPU": "true",
        "MAX_CONCURRENT_JOBS": "2"
    }
    
    @staticmethod
    def load_settings(env_path: Path) -> Settings:
        """
        Load settings from .env file using python-dotenv.
        
        Args:
            env_path: Path to the .env file
            
        Returns:
            Settings object with loaded values
            
        Raises:
            FilesystemError: If file cannot be read
            ConfigurationError: If settings format is invalid
        """
        try:
            # Create .env file with defaults if it doesn't exist
            if not env_path.exists():
                SettingsService._create_default_env(env_path)
            
            # Load environment variables from .env file
            env_values = dotenv_values(env_path)
            
            # Map environment variable names to Settings field names
            settings_data = {
                "ngc_api_key": env_values.get("NGC_API_KEY") or None,
                "huggingface_token": env_values.get("HUGGINGFACE_TOKEN") or None,
                "wandb_api_key": env_values.get("WANDB_API_KEY") or None,
                "checkpoint_dir": env_values.get("CHECKPOINT_DIR", "/checkpoints"),
                "log_dir": env_values.get("LOG_DIR", "/logs"),
                "enable_gpu": env_values.get("ENABLE_GPU", "true").lower() == "true",
                "max_concurrent_jobs": int(env_values.get("MAX_CONCURRENT_JOBS", "2"))
            }
            
            return Settings(**settings_data)
            
        except PermissionError as e:
            raise FilesystemError(
                f"Permission denied reading settings file: {env_path}",
                details={"path": str(env_path), "error": str(e)}
            )
        except ValueError as e:
            raise ConfigurationError(
                f"Invalid settings format in {env_path}",
                details={"error": str(e)}
            )
        except Exception as e:
            raise FilesystemError(
                f"Failed to load settings from {env_path}",
                details={"error": str(e)}
            )
    
    @staticmethod
    def save_settings(settings: Settings, env_path: Path) -> None:
        """
        Save settings to .env file.
        
        For bind-mounted files (Docker), uses direct write instead of atomic rename
        to avoid cross-device link errors.
        
        Args:
            settings: Settings object to persist
            env_path: Path to the .env file
            
        Raises:
            FilesystemError: If file cannot be written
        """
        try:
            # Ensure parent directory exists
            env_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Map Settings fields to environment variable names
            env_data = {
                "NGC_API_KEY": settings.ngc_api_key or "",
                "HUGGINGFACE_TOKEN": settings.huggingface_token or "",
                "WANDB_API_KEY": settings.wandb_api_key or "",
                "CHECKPOINT_DIR": settings.checkpoint_dir,
                "LOG_DIR": settings.log_dir,
                "ENABLE_GPU": "true" if settings.enable_gpu else "false",
                "MAX_CONCURRENT_JOBS": str(settings.max_concurrent_jobs)
            }
            
            # Direct write for bind-mounted files (avoids cross-device rename issues)
            with open(env_path, 'w', encoding='utf-8') as f:
                f.write("# NeMo UI Settings\n")
                f.write("# This file is auto-generated. Edit via the Settings UI.\n\n")
                
                # Write API keys section
                f.write("# API Keys\n")
                f.write(f"NGC_API_KEY={env_data['NGC_API_KEY']}\n")
                f.write(f"HUGGINGFACE_TOKEN={env_data['HUGGINGFACE_TOKEN']}\n")
                f.write(f"WANDB_API_KEY={env_data['WANDB_API_KEY']}\n\n")
                
                # Write paths section
                f.write("# Paths\n")
                f.write(f"CHECKPOINT_DIR={env_data['CHECKPOINT_DIR']}\n")
                f.write(f"LOG_DIR={env_data['LOG_DIR']}\n\n")
                
                # Write system settings section
                f.write("# System Settings\n")
                f.write(f"ENABLE_GPU={env_data['ENABLE_GPU']}\n")
                f.write(f"MAX_CONCURRENT_JOBS={env_data['MAX_CONCURRENT_JOBS']}\n")
                
        except PermissionError as e:
            raise FilesystemError(
                f"Permission denied writing settings file: {env_path}",
                details={"path": str(env_path), "error": str(e)}
            )
        except Exception as e:
            raise FilesystemError(
                f"Failed to save settings to {env_path}",
                details={"error": str(e)}
            )
    
    @staticmethod
    def _create_default_env(env_path: Path) -> None:
        """
        Create .env file with default values.
        
        Args:
            env_path: Path where .env file should be created
            
        Raises:
            FilesystemError: If file cannot be created
        """
        try:
            # Create parent directory if needed
            env_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create default settings object
            default_settings = Settings()
            
            # Save defaults to file
            SettingsService.save_settings(default_settings, env_path)
            
        except Exception as e:
            raise FilesystemError(
                f"Failed to create default .env file at {env_path}",
                details={"error": str(e)}
            )
    
    @staticmethod
    def validate_path(path: Path) -> PathValidation:
        """
        Validate filesystem path and check permissions.
        
        Args:
            path: Path to validate
            
        Returns:
            PathValidation with exists, readable, writable, can_create flags
        """
        try:
            path_str = str(path)
            exists = path.exists()
            readable = False
            writable = False
            can_create = False
            error_message = None
            
            if exists:
                # Path exists, check permissions
                readable = os.access(path, os.R_OK)
                writable = os.access(path, os.W_OK)
                can_create = False  # Already exists
            else:
                # Path doesn't exist, check if we can create it
                parent = path.parent
                if parent.exists():
                    can_create = os.access(parent, os.W_OK)
                    if not can_create:
                        error_message = f"Cannot create path: no write permission to parent directory {parent}"
                else:
                    # Try to create parent directories
                    try:
                        parent.mkdir(parents=True, exist_ok=True)
                        can_create = True
                    except PermissionError:
                        can_create = False
                        error_message = f"Cannot create path: no permission to create parent directories"
                    except Exception as e:
                        can_create = False
                        error_message = f"Cannot create path: {str(e)}"
            
            return PathValidation(
                path=path_str,
                exists=exists,
                readable=readable,
                writable=writable,
                can_create=can_create,
                error_message=error_message
            )
            
        except Exception as e:
            return PathValidation(
                path=str(path),
                exists=False,
                readable=False,
                writable=False,
                can_create=False,
                error_message=f"Path validation failed: {str(e)}"
            )
    
    @staticmethod
    async def verify_api_key(service: str, api_key: str) -> VerificationResult:
        """
        Verify API key by making real API call to external service.
        
        Args:
            service: Service name ("ngc", "huggingface", "wandb")
            api_key: API key to verify
            
        Returns:
            VerificationResult with valid flag and username or error
            
        Raises:
            APIKeyError: If verification fails due to API issues
        """
        if not api_key or not api_key.strip():
            return VerificationResult(
                service=service,
                valid=False,
                error_message="API key is empty"
            )
        
        try:
            if service.lower() == "ngc":
                return await SettingsService._verify_ngc_api_key(api_key)
            elif service.lower() == "huggingface":
                return await SettingsService._verify_huggingface_token(api_key)
            elif service.lower() == "wandb":
                return await SettingsService._verify_wandb_api_key(api_key)
            else:
                return VerificationResult(
                    service=service,
                    valid=False,
                    error_message=f"Unknown service: {service}"
                )
                
        except Exception as e:
            raise APIKeyError(
                f"Failed to verify {service} API key",
                details={"service": service, "error": str(e)}
            )
    
    @staticmethod
    async def _verify_ngc_api_key(api_key: str) -> VerificationResult:
        """
        Verify NGC API key by making authentication request.
        
        Args:
            api_key: NGC API key to verify
            
        Returns:
            VerificationResult with verification status
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "https://api.ngc.nvidia.com/v2/users/me",
                    headers={"Authorization": f"Bearer {api_key}"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    username = data.get("email", "Unknown")
                    return VerificationResult(
                        service="ngc",
                        valid=True,
                        username=username
                    )
                elif response.status_code == 401:
                    return VerificationResult(
                        service="ngc",
                        valid=False,
                        error_message="Invalid NGC API key"
                    )
                else:
                    return VerificationResult(
                        service="ngc",
                        valid=False,
                        error_message=f"NGC API returned status {response.status_code}"
                    )
                    
        except httpx.TimeoutException:
            return VerificationResult(
                service="ngc",
                valid=False,
                error_message="Request timeout - NGC API not reachable"
            )
        except Exception as e:
            return VerificationResult(
                service="ngc",
                valid=False,
                error_message=f"Network error: {str(e)}"
            )
    
    @staticmethod
    async def _verify_huggingface_token(token: str) -> VerificationResult:
        """
        Verify HuggingFace token by making API request to retrieve username.
        
        Args:
            token: HuggingFace token to verify
            
        Returns:
            VerificationResult with verification status and username
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "https://huggingface.co/api/whoami",
                    headers={"Authorization": f"Bearer {token}"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    username = data.get("name", "Unknown")
                    return VerificationResult(
                        service="huggingface",
                        valid=True,
                        username=username
                    )
                elif response.status_code == 401:
                    return VerificationResult(
                        service="huggingface",
                        valid=False,
                        error_message="Invalid HuggingFace token"
                    )
                else:
                    return VerificationResult(
                        service="huggingface",
                        valid=False,
                        error_message=f"HuggingFace API returned status {response.status_code}"
                    )
                    
        except httpx.TimeoutException:
            return VerificationResult(
                service="huggingface",
                valid=False,
                error_message="Request timeout - HuggingFace API not reachable"
            )
        except Exception as e:
            return VerificationResult(
                service="huggingface",
                valid=False,
                error_message=f"Network error: {str(e)}"
            )
    
    @staticmethod
    async def _verify_wandb_api_key(api_key: str) -> VerificationResult:
        """
        Verify Weights & Biases API key by making authentication request.
        
        Args:
            api_key: W&B API key to verify
            
        Returns:
            VerificationResult with verification status
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "https://api.wandb.ai/users/me",
                    headers={"Authorization": f"Bearer {api_key}"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    username = data.get("username", "Unknown")
                    return VerificationResult(
                        service="wandb",
                        valid=True,
                        username=username
                    )
                elif response.status_code == 401:
                    return VerificationResult(
                        service="wandb",
                        valid=False,
                        error_message="Invalid Weights & Biases API key"
                    )
                else:
                    return VerificationResult(
                        service="wandb",
                        valid=False,
                        error_message=f"W&B API returned status {response.status_code}"
                    )
                    
        except httpx.TimeoutException:
            return VerificationResult(
                service="wandb",
                valid=False,
                error_message="Request timeout - W&B API not reachable"
            )
        except Exception as e:
            return VerificationResult(
                service="wandb",
                valid=False,
                error_message=f"Network error: {str(e)}"
            )
