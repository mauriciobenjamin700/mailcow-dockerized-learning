"""Admin REST client tests (HTTP mocked via respx)."""

import httpx
import pytest
import respx

from mailcow_sdk import AdminClient, MailcowSettings
from mailcow_sdk.exceptions import AuthError, NotFoundError


@pytest.mark.asyncio
async def test_list_domains_returns_parsed_models(settings: MailcowSettings) -> None:
    """list_domains should return a list of Domain models."""
    async with AdminClient(settings) as client, respx.mock(assert_all_called=True) as router:
        router.get("https://mail.test/api/v1/get/domain/all").mock(
            return_value=httpx.Response(
                200,
                json=[
                    {"domain": "example.com", "mailboxes": 3, "aliases": 2, "active": True},
                    {"domain": "other.com", "mailboxes": 1, "aliases": 0, "active": False},
                ],
            )
        )

        domains = await client.list_domains()

    assert len(domains) == 2
    assert domains[0].domain_name == "example.com"
    assert domains[0].mailboxes == 3
    assert domains[1].active is False


@pytest.mark.asyncio
async def test_list_mailboxes_empty_returns_empty_list(settings: MailcowSettings) -> None:
    """Collection endpoints must return [] on no matches."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/mailbox/empty.com").mock(
            return_value=httpx.Response(200, json=[])
        )

        mailboxes = await client.list_mailboxes("empty.com")

    assert mailboxes == []


@pytest.mark.asyncio
async def test_get_mailbox_404_raises(settings: MailcowSettings) -> None:
    """Single-resource lookup must raise NotFoundError when missing."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/mailbox/missing@example.com").mock(
            return_value=httpx.Response(404, json={"error": "not found"})
        )

        with pytest.raises(NotFoundError):
            await client.get_mailbox("missing@example.com")


@pytest.mark.asyncio
async def test_invalid_api_key_raises_auth_error(settings: MailcowSettings) -> None:
    """A 401 response must raise AuthError."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/status/version").mock(
            return_value=httpx.Response(401, json={"error": "unauthorized"})
        )

        with pytest.raises(AuthError):
            await client.version()


@pytest.mark.asyncio
async def test_add_mailbox_sends_expected_payload(settings: MailcowSettings) -> None:
    """add_mailbox must POST the right payload shape."""
    async with AdminClient(settings) as client, respx.mock() as router:
        route = router.post("https://mail.test/api/v1/add/mailbox").mock(
            return_value=httpx.Response(200, json={"msg": "ok"})
        )

        await client.add_mailbox(
            local_part="alice",
            domain="example.com",
            password="s3cret",
            quota=2048,
        )

    body = route.calls[0].request.content
    assert b'"local_part":"alice"' in body
    assert b'"domain":"example.com"' in body
    assert b'"quota":2048' in body
