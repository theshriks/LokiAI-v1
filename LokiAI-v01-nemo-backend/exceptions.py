"""Custom exception classes for NeMo UI."""
from typing import Optional, Dict, Any


class NeMoUIException(Exception):
    """Base exception for all NeMo UI errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class FilesystemError(NeMoUIException):
    """Errors related to filesystem operations."""
    pass


class APIKeyError(NeMoUIException):
    """Errors related to API key verification."""
    pass


class JobExecutionError(NeMoUIException):
    """Errors related to job execution."""
    pass


class ConfigurationError(NeMoUIException):
    """Errors related to configuration parsing."""
    pass


class CheckpointError(NeMoUIException):
    """Errors related to checkpoint operations."""
    pass


class DownloadError(NeMoUIException):
    """Errors related to NGC downloads."""
    pass


class AuthenticationError(NeMoUIException):
    """Errors related to authentication failures."""
    pass


class NetworkError(NeMoUIException):
    """Errors related to network operations."""
    pass


class SystemCommandError(NeMoUIException):
    """Errors related to system command operations."""
    pass
