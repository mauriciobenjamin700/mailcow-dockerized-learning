"""SDK exception hierarchy."""

from typing import Any


class MailcowError(Exception):
    """Base exception for all SDK errors."""


class AuthError(MailcowError):
    """Raised when authentication against mailcow fails."""


class APIError(MailcowError):
    """Raised when the Admin REST API returns a non-success response.

    Attributes:
        status_code: HTTP status code returned by the API.
        payload: Decoded response body, if available.
    """

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        payload: Any | None = None,
    ) -> None:
        """Initialize the API error.

        Args:
            message: Human-readable error message.
            status_code: HTTP status code from the API response.
            payload: Decoded response body, if any.
        """
        super().__init__(message)
        self.status_code: int | None = status_code
        self.payload: Any | None = payload


class NotFoundError(APIError):
    """Raised when a single resource lookup yields no result."""


class ValidationError(MailcowError):
    """Raised when an input payload fails validation before being sent."""


class TransportError(MailcowError):
    """Raised on network/transport-level failures (IMAP/SMTP/Sieve)."""
