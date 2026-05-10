"""InboxClient state-machine tests (no real IMAP server)."""

import pytest

from mailcow_sdk import InboxClient, MailcowSettings
from mailcow_sdk.exceptions import TransportError


@pytest.mark.asyncio
async def test_select_without_connect_raises(settings: MailcowSettings) -> None:
    """Any operation before connect() must raise TransportError."""
    client = InboxClient(settings)
    with pytest.raises(TransportError):
        await client.select()


@pytest.mark.asyncio
async def test_fetch_without_connect_raises(settings: MailcowSettings) -> None:
    """fetch() before connect() must also raise."""
    client = InboxClient(settings)
    with pytest.raises(TransportError):
        await client.fetch("1")


@pytest.mark.asyncio
async def test_close_is_idempotent(settings: MailcowSettings) -> None:
    """close() must be safe to call without an active client."""
    client = InboxClient(settings)
    await client.close()
    await client.close()


@pytest.mark.asyncio
async def test_mark_seen_without_connect_raises(settings: MailcowSettings) -> None:
    """Flag operations before connect must raise TransportError."""
    client = InboxClient(settings)
    with pytest.raises(TransportError):
        await client.mark_seen("1")
