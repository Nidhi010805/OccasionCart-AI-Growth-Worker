"""Application-level exceptions.

This is a minimal foundation. The full domain-specific error/policy system
(budget violations, approval errors, inventory conflicts, etc.) will be
built out later.
"""

from typing import Any


class AppException(Exception):
    """Base exception for all application/domain errors.

    Attributes:
        code: A short machine-readable error code, e.g. "NOT_FOUND".
        message: A human-readable description of the error.
        details: Optional extra structured context about the error.
        status_code: The HTTP status code that should be returned.
    """

    def __init__(
        self,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
        status_code: int = 400,
    ) -> None:
        self.code = code
        self.message = message
        self.details = details or {}
        self.status_code = status_code
        super().__init__(message)
