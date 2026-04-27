from __future__ import annotations


class ApplicationError(Exception):
    """Base application exception."""


class ConfigurationError(ApplicationError):
    """Raised when application configuration is invalid."""


class AuthenticationError(ApplicationError):
    """Raised when authentication fails."""


class AuthorizationError(ApplicationError):
    """Raised when a user cannot access a resource."""


class ResourceNotFoundError(ApplicationError):
    """Raised when a resource cannot be found."""


class ValidationError(ApplicationError):
    """Raised when a request cannot be processed because of invalid data."""


class ConflictError(ApplicationError):
    """Raised when a state transition is invalid for the current resource state."""


class StorageOperationError(ApplicationError):
    """Raised when a local file storage operation fails."""


class UnsupportedRealShrikDBOperationError(ApplicationError):
    """Raised when real ShrikDB mode is selected without a backend implementation."""


class UnknownEventTypeError(ApplicationError):
    """Raised when an event type is not recognized by the projection builder."""


class InferenceBackendError(ApplicationError):
    """Base exception for inference backend failures."""


class InferenceBackendDisabledError(InferenceBackendError):
    """Raised when inference is disabled by configuration."""


class InferenceBackendUnavailableError(InferenceBackendError):
    """Raised when a configured inference backend cannot be reached or returns an error."""


class InferenceBackendResponseError(InferenceBackendError):
    """Raised when a backend returns a response that cannot be interpreted safely."""


class UnsupportedEvaluationExecutionError(ApplicationError):
    """Raised when evaluation execution is requested without a real backend implementation."""
