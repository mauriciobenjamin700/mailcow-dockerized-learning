"""MailcowClient facade tests."""

import pytest

from mailcow_sdk import (
    AdminClient,
    InboxClient,
    MailcowClient,
    MailcowSettings,
    SenderClient,
)


def test_facade_wires_subclients(settings: MailcowSettings) -> None:
    """Constructing MailcowClient must wire admin/inbox/sender."""
    mc = MailcowClient(settings)

    assert isinstance(mc.admin, AdminClient)
    assert isinstance(mc.inbox, InboxClient)
    assert isinstance(mc.sender, SenderClient)
    assert mc.settings is settings


def test_facade_uses_default_settings_when_none(
    monkeypatch: pytest.MonkeyPatch, tmp_path: "object"
) -> None:
    """Passing no settings must trigger MailcowSettings()."""
    monkeypatch.chdir(tmp_path)  # type: ignore[arg-type]
    for key in [
        "MAILCOW_BASE_URL",
        "MAILCOW_API_KEY",
        "MAILCOW_HOST",
        "MAILCOW_USER",
        "MAILCOW_PASSWORD",
    ]:
        monkeypatch.delenv(key, raising=False)

    mc = MailcowClient()
    assert isinstance(mc.settings, MailcowSettings)


@pytest.mark.asyncio
async def test_facade_close_is_safe_without_open_connections(
    settings: MailcowSettings,
) -> None:
    """close() must be safe to call without ever having connected."""
    mc = MailcowClient(settings)
    await mc.close()


def test_facade_sieve_is_lazy(settings: MailcowSettings) -> None:
    """Accessing .sieve must not happen eagerly on construction."""
    mc = MailcowClient(settings)
    assert mc._sieve_instance is None
