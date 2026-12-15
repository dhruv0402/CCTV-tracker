"""Typed domain and API error classes."""

from typing import Any


class SionaError(Exception):
    """Base error for Siona Trace."""

    code: str = "INTERNAL_ERROR"
    status_code: int = 500

    def __init__(
        self, message: str, *, code: str | None = None, status_code: int | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code

    def to_payload(self, request_id: str) -> dict[str, Any]:
        """Format error payload per 04_DATA_AND_API_SPEC.md."""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "request_id": request_id,
            }
        }


class CaseNotApprovedError(SionaError):
    code = "CASE_NOT_APPROVED"
    status_code = 403


class OutOfScopeError(SionaError):
    code = "OUT_OF_SCOPE"
    status_code = 403


class ForbiddenError(SionaError):
    code = "FORBIDDEN"
    status_code = 403


class NotFoundError(SionaError):
    code = "NOT_FOUND"
    status_code = 404


class ValidationError(SionaError):
    code = "VALIDATION_ERROR"
    status_code = 422


class ConflictError(SionaError):
    code = "CONFLICT"
    status_code = 409
