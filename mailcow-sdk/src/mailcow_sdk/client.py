"""Top-level facade combining Admin, Inbox, Sender and Sieve clients."""

from __future__ import annotations

from types import TracebackType
from typing import TYPE_CHECKING, Self

from mailcow_sdk.admin import AdminClient
from mailcow_sdk.config import MailcowSettings
from mailcow_sdk.inbox import InboxClient
from mailcow_sdk.sender import SenderClient

if TYPE_CHECKING:
    from mailcow_sdk.sieve import SieveClient


class MailcowClient:
    """Single entry point for every mailcow integration channel.

    Exposes:
        admin: REST Admin API.
        inbox: IMAP reader.
        sender: SMTP submitter.
        sieve: ManageSieve client (lazy, requires the [sieve] extra).

    Use as an async context manager to open and close all underlying
    connections in one shot, or instantiate and manage each sub-client
    individually for finer control.
    """

    def __init__(self, settings: MailcowSettings | None = None) -> None:
        """Initialize the facade.

        Args:
            settings: Optional pre-built settings. If omitted, a new
                :class:`MailcowSettings` is constructed (which loads
                environment variables and a local ``.env`` file).
        """
        self.settings: MailcowSettings = settings or MailcowSettings()
        self.admin: AdminClient = AdminClient(self.settings)
        self.inbox: InboxClient = InboxClient(self.settings)
        self.sender: SenderClient = SenderClient(self.settings)
        self._sieve_instance: SieveClient | None = None

    @property
    def sieve(self) -> SieveClient:
        """Lazily-instantiated ManageSieve client.

        Returns:
            A :class:`SieveClient` instance.

        Raises:
            TransportError: If the optional ``sievelib`` dependency is missing.
        """
        if self._sieve_instance is None:
            from mailcow_sdk.sieve import SieveClient

            self._sieve_instance = SieveClient(self.settings)
        return self._sieve_instance

    async def __aenter__(self) -> Self:
        """Open inbox and sender connections (admin is HTTP-only, lazy)."""
        await self.inbox.connect()
        await self.sender.connect()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Close every opened connection."""
        await self.close()

    async def close(self) -> None:
        """Close every opened connection."""
        await self.inbox.close()
        await self.sender.close()
        await self.admin.close()
        if self._sieve_instance is not None:
            await self._sieve_instance.close()
