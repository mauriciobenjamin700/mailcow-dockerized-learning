"""Async client for the mailcow Admin REST API.

Wraps the endpoints documented at ``https://<mailcow-host>/api/``. The client
uses ``httpx.AsyncClient`` under the hood and converts non-success responses
into :class:`mailcow_sdk.exceptions.APIError` (or its subclasses).

Resource groups covered:
    * Domains
    * Mailboxes
    * Aliases
    * DKIM keys
    * Mail queue (Postfix)
    * Rspamd actions / spam learning
    * Server status / version
    * Logs (postfix, dovecot, rspamd, sogo, watchdog, acme, etc.)
"""

from types import TracebackType
from typing import Any, Self

import httpx

from mailcow_sdk.config import MailcowSettings
from mailcow_sdk.exceptions import APIError, AuthError, NotFoundError
from mailcow_sdk.models import Alias, DkimKey, Domain, Mailbox, QueueItem


class AdminClient:
    """Async client for the mailcow Admin REST API."""

    def __init__(self, settings: MailcowSettings) -> None:
        """Initialize the admin client.

        Args:
            settings: Loaded SDK settings (base URL, API key, timeouts).
        """
        self.settings: MailcowSettings = settings
        self._client: httpx.AsyncClient = httpx.AsyncClient(
            base_url=settings.base_url.rstrip("/"),
            headers={
                "X-API-Key": settings.api_key.get_secret_value(),
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            timeout=settings.request_timeout,
            verify=settings.verify_ssl,
        )

    async def __aenter__(self) -> Self:
        """Enter the async context manager."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Close the underlying HTTP client."""
        await self.close()

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: Any | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Perform an HTTP request and decode the JSON response.

        Args:
            method: HTTP verb (GET, POST, etc.).
            path: API path (e.g. ``/api/v1/get/domain/all``).
            json: Optional JSON payload.
            params: Optional query string parameters.

        Returns:
            Decoded JSON body.

        Raises:
            AuthError: If the API key is rejected.
            NotFoundError: If a single-resource lookup returns 404.
            APIError: For any other non-success status code.
        """
        try:
            response: httpx.Response = await self._client.request(
                method, path, json=json, params=params
            )
        except httpx.HTTPError as exc:
            raise APIError(f"Transport error: {exc}") from exc

        if response.status_code == 401:
            raise AuthError("Invalid mailcow API key.")
        if response.status_code == 404:
            raise NotFoundError(
                f"Resource not found: {method} {path}",
                status_code=response.status_code,
            )
        if response.status_code >= 400:
            raise APIError(
                f"Admin API error: {response.status_code} {response.text}",
                status_code=response.status_code,
                payload=_safe_json(response),
            )

        return _safe_json(response)

    async def version(self) -> dict[str, Any]:
        """Return the mailcow server version payload."""
        return await self._request("GET", "/api/v1/get/status/version")

    async def status_containers(self) -> dict[str, Any]:
        """Return docker container status as reported by dockerapi."""
        return await self._request("GET", "/api/v1/get/status/containers")

    async def list_domains(self) -> list[Domain]:
        """List all managed domains."""
        data = await self._request("GET", "/api/v1/get/domain/all")
        return [Domain.model_validate(item) for item in _ensure_list(data)]

    async def get_domain(self, domain: str) -> Domain:
        """Fetch a single domain by name.

        Args:
            domain: Fully-qualified domain name.

        Returns:
            The matching Domain.

        Raises:
            NotFoundError: If the domain does not exist.
        """
        data = await self._request("GET", f"/api/v1/get/domain/{domain}")
        items = _ensure_list(data)
        if not items:
            raise NotFoundError(f"Domain not found: {domain}")
        return Domain.model_validate(items[0])

    async def add_domain(
        self,
        domain: str,
        *,
        description: str = "",
        max_quota_for_mbox: int = 3072,
        max_quota_for_domain: int = 10240,
        mailboxes: int = 10,
        aliases: int = 400,
        defquota: int = 1024,
        active: bool = True,
    ) -> dict[str, Any]:
        """Create a new managed domain.

        Args:
            domain: Fully-qualified domain name.
            description: Free-text description.
            max_quota_for_mbox: Max quota (MB) per mailbox.
            max_quota_for_domain: Aggregate quota (MB) for the domain.
            mailboxes: Maximum number of mailboxes allowed.
            aliases: Maximum number of aliases allowed.
            defquota: Default mailbox quota (MB).
            active: Whether the domain should be active immediately.

        Returns:
            Raw API response payload.
        """
        payload: dict[str, Any] = {
            "domain": domain,
            "description": description,
            "maxquota": max_quota_for_mbox,
            "quota": max_quota_for_domain,
            "mailboxes": mailboxes,
            "aliases": aliases,
            "defquota": defquota,
            "active": "1" if active else "0",
            "restart_sogo": "1",
        }
        return await self._request("POST", "/api/v1/add/domain", json=payload)

    async def delete_domain(self, domain: str) -> dict[str, Any]:
        """Delete a domain.

        Args:
            domain: Fully-qualified domain name.

        Returns:
            Raw API response payload.
        """
        return await self._request("POST", "/api/v1/delete/domain", json=[domain])

    async def list_mailboxes(self, domain: str = "all") -> list[Mailbox]:
        """List mailboxes, optionally filtered by domain.

        Args:
            domain: Domain to filter by, or ``"all"`` for every mailbox.

        Returns:
            A list of mailboxes (empty if none match).
        """
        data = await self._request("GET", f"/api/v1/get/mailbox/{domain}")
        return [Mailbox.model_validate(item) for item in _ensure_list(data)]

    async def get_mailbox(self, email: str) -> Mailbox:
        """Fetch a single mailbox by email address.

        Args:
            email: Full mailbox address (``local@domain``).

        Returns:
            The matching Mailbox.

        Raises:
            NotFoundError: If the mailbox does not exist.
        """
        data = await self._request("GET", f"/api/v1/get/mailbox/{email}")
        items = _ensure_list(data)
        if not items:
            raise NotFoundError(f"Mailbox not found: {email}")
        return Mailbox.model_validate(items[0])

    async def add_mailbox(
        self,
        local_part: str,
        domain: str,
        password: str,
        *,
        name: str = "",
        quota: int = 1024,
        active: bool = True,
        force_pw_update: bool = False,
        tls_enforce_in: bool = True,
        tls_enforce_out: bool = True,
    ) -> dict[str, Any]:
        """Create a new mailbox.

        Args:
            local_part: Local part of the address (before the ``@``).
            domain: Domain the mailbox belongs to.
            password: Initial password.
            name: Display name.
            quota: Quota in MB.
            active: Whether the mailbox should be active immediately.
            force_pw_update: Force the user to change password on first login.
            tls_enforce_in: Enforce TLS for incoming messages.
            tls_enforce_out: Enforce TLS for outgoing messages.

        Returns:
            Raw API response payload.
        """
        payload: dict[str, Any] = {
            "local_part": local_part,
            "domain": domain,
            "name": name or local_part,
            "quota": quota,
            "password": password,
            "password2": password,
            "active": "1" if active else "0",
            "force_pw_update": "1" if force_pw_update else "0",
            "tls_enforce_in": "1" if tls_enforce_in else "0",
            "tls_enforce_out": "1" if tls_enforce_out else "0",
        }
        return await self._request("POST", "/api/v1/add/mailbox", json=payload)

    async def update_mailbox(self, email: str, attrs: dict[str, Any]) -> dict[str, Any]:
        """Update an existing mailbox.

        Args:
            email: Full mailbox address.
            attrs: Attributes to update (see mailcow API for the full set).

        Returns:
            Raw API response payload.
        """
        payload: dict[str, Any] = {"items": [email], "attr": attrs}
        return await self._request("POST", "/api/v1/edit/mailbox", json=payload)

    async def delete_mailbox(self, email: str) -> dict[str, Any]:
        """Delete a mailbox.

        Args:
            email: Full mailbox address.

        Returns:
            Raw API response payload.
        """
        return await self._request("POST", "/api/v1/delete/mailbox", json=[email])

    async def list_aliases(self, domain: str = "all") -> list[Alias]:
        """List aliases, optionally filtered by domain.

        Args:
            domain: Domain to filter by, or ``"all"`` for every alias.

        Returns:
            A list of aliases (empty if none match).
        """
        data = await self._request("GET", f"/api/v1/get/alias/{domain}")
        return [Alias.model_validate(item) for item in _ensure_list(data)]

    async def add_alias(
        self,
        address: str,
        goto: str,
        *,
        active: bool = True,
        sogo_visible: bool = True,
    ) -> dict[str, Any]:
        """Create an alias.

        Args:
            address: Source address (the alias).
            goto: Comma-separated destination addresses.
            active: Whether the alias should be active immediately.
            sogo_visible: Whether the alias should show up in SOGo.

        Returns:
            Raw API response payload.
        """
        payload: dict[str, Any] = {
            "address": address,
            "goto": goto,
            "active": "1" if active else "0",
            "sogo_visible": "1" if sogo_visible else "0",
        }
        return await self._request("POST", "/api/v1/add/alias", json=payload)

    async def delete_alias(self, alias_id: int) -> dict[str, Any]:
        """Delete an alias by id.

        Args:
            alias_id: Numeric alias id.

        Returns:
            Raw API response payload.
        """
        return await self._request("POST", "/api/v1/delete/alias", json=[alias_id])

    async def list_dkim_keys(self) -> list[DkimKey]:
        """List all DKIM keys configured on the server."""
        data = await self._request("GET", "/api/v1/get/dkim/all")
        return [DkimKey.model_validate(item) for item in _ensure_list(data)]

    async def get_dkim(self, domain: str) -> DkimKey:
        """Fetch the DKIM key for a domain.

        Args:
            domain: Domain to inspect.

        Returns:
            The DKIM key.

        Raises:
            NotFoundError: If no key is configured for the domain.
        """
        data = await self._request("GET", f"/api/v1/get/dkim/{domain}")
        if not data:
            raise NotFoundError(f"DKIM key not found for: {domain}")
        return DkimKey.model_validate(data)

    async def add_dkim(self, domain: str, selector: str = "dkim", length: int = 2048) -> Any:
        """Generate a DKIM key for a domain.

        Args:
            domain: Domain the key should be issued for.
            selector: DKIM selector (defaults to ``dkim``).
            length: Key length in bits.

        Returns:
            Raw API response payload.
        """
        payload: dict[str, Any] = {
            "domains": domain,
            "dkim_selector": selector,
            "key_size": length,
        }
        return await self._request("POST", "/api/v1/add/dkim", json=payload)

    async def list_queue(self) -> list[QueueItem]:
        """List items currently in the Postfix mail queue."""
        data = await self._request("GET", "/api/v1/get/mailq/all")
        return [QueueItem.model_validate(item) for item in _ensure_list(data)]

    async def flush_queue(self) -> Any:
        """Flush the Postfix mail queue (force delivery attempt)."""
        return await self._request("POST", "/api/v1/edit/mailq", json={"action": "flush"})

    async def delete_queue(self) -> Any:
        """Delete all items from the Postfix mail queue."""
        return await self._request("POST", "/api/v1/edit/mailq", json={"action": "delete"})

    async def learn_spam(self, email: str, raw_message: bytes) -> Any:
        """Submit a raw message to rspamd's spam learner.

        Args:
            email: Owner mailbox of the learning sample.
            raw_message: Raw RFC822 message bytes.

        Returns:
            Raw API response payload.
        """
        payload: dict[str, Any] = {
            "msgtype": "spam",
            "user": email,
            "msg": raw_message.decode("utf-8", errors="ignore"),
        }
        return await self._request("POST", "/api/v1/edit/rspamd-spam-learn", json=payload)

    async def learn_ham(self, email: str, raw_message: bytes) -> Any:
        """Submit a raw message to rspamd's ham learner.

        Args:
            email: Owner mailbox of the learning sample.
            raw_message: Raw RFC822 message bytes.

        Returns:
            Raw API response payload.
        """
        payload: dict[str, Any] = {
            "msgtype": "ham",
            "user": email,
            "msg": raw_message.decode("utf-8", errors="ignore"),
        }
        return await self._request("POST", "/api/v1/edit/rspamd-ham-learn", json=payload)

    async def tail_log(self, name: str, lines: int = 100) -> list[dict[str, Any]]:
        """Tail a named mailcow log.

        Args:
            name: Log name (e.g. ``postfix``, ``dovecot``, ``rspamd-history``,
                ``sogo``, ``watchdog``, ``acme``, ``netfilter``, ``api``).
            lines: How many trailing entries to fetch.

        Returns:
            A list of log entries (empty if the log is empty).
        """
        data = await self._request("GET", f"/api/v1/get/logs/{name}/{lines}")
        return _ensure_list(data)


def _safe_json(response: httpx.Response) -> Any:
    """Decode a JSON response or return raw text on failure."""
    try:
        return response.json()
    except ValueError:
        return response.text


def _ensure_list(payload: Any) -> list[Any]:
    """Coerce a value into a list (empty if None/empty, single-wrapped if dict)."""
    if payload is None:
        return []
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        return [payload]
    if isinstance(payload, str) and not payload.strip():
        return []
    return [payload]
