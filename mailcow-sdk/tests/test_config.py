"""MailcowSettings tests."""

import os
from pathlib import Path

import pytest
from pydantic import SecretStr

from mailcow_sdk import MailcowSettings


def test_defaults_load_without_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Settings should fall back to defaults when no env vars are set."""
    for key in list(os.environ):
        if key.startswith("MAILCOW_"):
            monkeypatch.delenv(key)
    monkeypatch.chdir(tmp_path)

    settings = MailcowSettings()

    assert settings.base_url == "https://localhost"
    assert settings.imap_port == 993
    assert settings.smtp_port == 587
    assert settings.sieve_port == 4190
    assert settings.use_tls is True
    assert settings.verify_ssl is True
    assert settings.api_key.get_secret_value() == ""


def test_overrides_via_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Env vars with the MAILCOW_ prefix must override defaults."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MAILCOW_BASE_URL", "https://mx.example.com")
    monkeypatch.setenv("MAILCOW_API_KEY", "abc123")
    monkeypatch.setenv("MAILCOW_USER", "alice@example.com")
    monkeypatch.setenv("MAILCOW_IMAP_PORT", "9999")
    monkeypatch.setenv("MAILCOW_USE_TLS", "false")

    settings = MailcowSettings()

    assert settings.base_url == "https://mx.example.com"
    assert settings.api_key.get_secret_value() == "abc123"
    assert settings.user == "alice@example.com"
    assert settings.imap_port == 9999
    assert settings.use_tls is False


def test_secret_str_does_not_leak_in_repr() -> None:
    """SecretStr values must not appear in the repr."""
    settings = MailcowSettings(
        base_url="https://x",
        api_key=SecretStr("supersecret"),
        password=SecretStr("alsosecret"),
    )
    rendered = repr(settings)
    assert "supersecret" not in rendered
    assert "alsosecret" not in rendered
