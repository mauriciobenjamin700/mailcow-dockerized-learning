"""Shared pytest fixtures for the mailcow-sdk test suite."""

import pytest
from pydantic import SecretStr

from mailcow_sdk.config import MailcowSettings


@pytest.fixture
def settings() -> MailcowSettings:
    """Return deterministic settings for tests (no env lookup)."""
    return MailcowSettings(
        base_url="https://mail.test",
        api_key=SecretStr("test-api-key"),
        host="mail.test",
        user="user@test",
        password=SecretStr("pwd"),
        verify_ssl=False,
        use_tls=False,
    )
