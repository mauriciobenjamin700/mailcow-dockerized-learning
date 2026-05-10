"""ManageSieve client for installing server-side filter scripts.

Uses ``sievelib`` (if installed) wrapped in ``asyncio.to_thread`` to keep the
public API async. The dependency is optional — install with the ``[sieve]``
extra to enable this module.
"""

import asyncio
from types import TracebackType
from typing import Any, Self

from mailcow_sdk.config import MailcowSettings
from mailcow_sdk.exceptions import AuthError, TransportError
from mailcow_sdk.models import SieveScript

try:
    from sievelib.managesieve import Client as _SievelibClient
except ImportError:  # pragma: no cover - optional dep
    _SievelibClient = None  # type: ignore[assignment]


class SieveClient:
    """Async ManageSieve client.

    Methods:
        list_scripts: List all sieve scripts on the server.
        get_script: Download a script by name.
        upload_script: Upload (or overwrite) a script.
        activate_script: Activate a script.
        delete_script: Delete a script.
    """

    def __init__(self, settings: MailcowSettings) -> None:
        """Initialize the sieve client.

        Args:
            settings: Loaded SDK settings.

        Raises:
            TransportError: If the ``sievelib`` optional dependency is missing.
        """
        if _SievelibClient is None:
            raise TransportError(
                "sievelib is not installed. Install mailcow-sdk with the [sieve] extra."
            )
        self.settings: MailcowSettings = settings
        self._client: Any | None = None

    async def __aenter__(self) -> Self:
        """Open the ManageSieve connection on context entry."""
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Close the ManageSieve connection on context exit."""
        await self.close()

    async def connect(self) -> None:
        """Open the ManageSieve connection and authenticate."""
        assert _SievelibClient is not None
        self._client = _SievelibClient(self.settings.host, self.settings.sieve_port)
        try:
            await asyncio.to_thread(self._client.connect, None, None, self.settings.use_tls)
            authed = await asyncio.to_thread(
                self._client.authenticate,
                self.settings.user,
                self.settings.password.get_secret_value(),
            )
        except Exception as exc:
            raise TransportError(f"ManageSieve connection failed: {exc}") from exc
        if not authed:
            raise AuthError("ManageSieve authentication failed.")

    async def close(self) -> None:
        """Close the ManageSieve connection."""
        if self._client is None:
            return
        try:
            await asyncio.to_thread(self._client.logout)
        except Exception:  # noqa: BLE001 - best-effort close
            pass
        self._client = None

    async def list_scripts(self) -> list[SieveScript]:
        """List scripts available on the server.

        Returns:
            A list of :class:`SieveScript` (empty if none).
        """
        client = self._require_client()
        result = await asyncio.to_thread(client.listscripts)
        if not result:
            return []
        active, scripts = result
        return [SieveScript(name=name, active=(name == active)) for name in scripts]

    async def get_script(self, name: str) -> SieveScript:
        """Download a script by name.

        Args:
            name: Script name.

        Returns:
            The :class:`SieveScript` with its content populated.
        """
        client = self._require_client()
        content: str = await asyncio.to_thread(client.getscript, name)
        return SieveScript(name=name, content=content or "")

    async def upload_script(self, name: str, content: str) -> None:
        """Upload (create or overwrite) a script.

        Args:
            name: Script name.
            content: Sieve script source.
        """
        client = self._require_client()
        ok = await asyncio.to_thread(client.putscript, name, content)
        if not ok:
            raise TransportError(f"Failed to upload sieve script {name!r}.")

    async def activate_script(self, name: str) -> None:
        """Activate a previously uploaded script.

        Args:
            name: Script name.
        """
        client = self._require_client()
        ok = await asyncio.to_thread(client.setactive, name)
        if not ok:
            raise TransportError(f"Failed to activate sieve script {name!r}.")

    async def delete_script(self, name: str) -> None:
        """Delete a script by name.

        Args:
            name: Script name.
        """
        client = self._require_client()
        ok = await asyncio.to_thread(client.deletescript, name)
        if not ok:
            raise TransportError(f"Failed to delete sieve script {name!r}.")

    def _require_client(self) -> Any:
        """Return the underlying client or raise if not connected."""
        if self._client is None:
            raise TransportError("Sieve client is not connected. Call connect() first.")
        return self._client
