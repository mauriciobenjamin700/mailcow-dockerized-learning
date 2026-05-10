"""Exception hierarchy tests."""

from mailcow_sdk.exceptions import (
    APIError,
    AuthError,
    MailcowError,
    NotFoundError,
    TransportError,
    ValidationError,
)


def test_hierarchy() -> None:
    """All SDK exceptions must descend from MailcowError."""
    assert issubclass(AuthError, MailcowError)
    assert issubclass(APIError, MailcowError)
    assert issubclass(NotFoundError, APIError)
    assert issubclass(ValidationError, MailcowError)
    assert issubclass(TransportError, MailcowError)


def test_api_error_carries_payload() -> None:
    """APIError must keep status_code and payload accessible."""
    err = APIError("bad", status_code=502, payload={"error": "upstream"})
    assert err.status_code == 502
    assert err.payload == {"error": "upstream"}
    assert "bad" in str(err)


def test_not_found_inherits_api_error_fields() -> None:
    """NotFoundError must accept the same args as APIError."""
    err = NotFoundError("missing", status_code=404)
    assert err.status_code == 404
    assert isinstance(err, APIError)
