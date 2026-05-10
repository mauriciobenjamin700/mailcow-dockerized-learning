"""Coverage for admin endpoints beyond the basic happy path."""

import httpx
import pytest
import respx

from mailcow_sdk import AdminClient, MailcowSettings
from mailcow_sdk.exceptions import APIError, NotFoundError


@pytest.mark.asyncio
async def test_version_endpoint(settings: MailcowSettings) -> None:
    """version() must call /api/v1/get/status/version."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/status/version").mock(
            return_value=httpx.Response(200, json={"version": "2026-03b"})
        )
        result = await client.version()
    assert result == {"version": "2026-03b"}


@pytest.mark.asyncio
async def test_status_containers(settings: MailcowSettings) -> None:
    """status_containers() must call /api/v1/get/status/containers."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/status/containers").mock(
            return_value=httpx.Response(
                200, json={"postfix-mailcow": {"state": {"Running": True}}}
            )
        )
        data = await client.status_containers()
    assert "postfix-mailcow" in data


@pytest.mark.asyncio
async def test_add_domain_payload(settings: MailcowSettings) -> None:
    """add_domain must POST the right payload."""
    async with AdminClient(settings) as client, respx.mock() as router:
        route = router.post("https://mail.test/api/v1/add/domain").mock(
            return_value=httpx.Response(200, json={"msg": "ok"})
        )
        await client.add_domain("example.com", description="prod", mailboxes=50)

    body = route.calls[0].request.content
    assert b'"domain":"example.com"' in body
    assert b'"description":"prod"' in body
    assert b'"mailboxes":50' in body
    assert b'"active":"1"' in body


@pytest.mark.asyncio
async def test_delete_domain_uses_list_payload(settings: MailcowSettings) -> None:
    """delete_domain must POST a JSON list with the domain name."""
    async with AdminClient(settings) as client, respx.mock() as router:
        route = router.post("https://mail.test/api/v1/delete/domain").mock(
            return_value=httpx.Response(200, json={"msg": "deleted"})
        )
        await client.delete_domain("old.com")

    assert route.calls[0].request.content == b'["old.com"]'


@pytest.mark.asyncio
async def test_list_aliases_empty(settings: MailcowSettings) -> None:
    """Empty alias list must return []."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/alias/all").mock(
            return_value=httpx.Response(200, json=[])
        )
        result = await client.list_aliases()
    assert result == []


@pytest.mark.asyncio
async def test_add_alias_payload(settings: MailcowSettings) -> None:
    """add_alias should send the expected payload."""
    async with AdminClient(settings) as client, respx.mock() as router:
        route = router.post("https://mail.test/api/v1/add/alias").mock(
            return_value=httpx.Response(200, json={"msg": "ok"})
        )
        await client.add_alias("info@example.com", "alice@example.com,bob@example.com")

    body = route.calls[0].request.content
    assert b'"address":"info@example.com"' in body
    assert b'"goto":"alice@example.com,bob@example.com"' in body


@pytest.mark.asyncio
async def test_get_dkim_missing_raises_not_found(settings: MailcowSettings) -> None:
    """An empty DKIM response must raise NotFoundError."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/dkim/missing.com").mock(
            return_value=httpx.Response(200, json=None)
        )
        with pytest.raises(NotFoundError):
            await client.get_dkim("missing.com")


@pytest.mark.asyncio
async def test_get_dkim_returns_model(settings: MailcowSettings) -> None:
    """A populated DKIM response must parse into a DkimKey."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/dkim/example.com").mock(
            return_value=httpx.Response(
                200,
                json={
                    "domain": "example.com",
                    "selector": "dkim",
                    "length": 2048,
                    "pubkey": "AAAA",
                    "dns_txt": "v=DKIM1; k=rsa; p=AAAA",
                },
            )
        )
        key = await client.get_dkim("example.com")

    assert key.domain == "example.com"
    assert key.length == 2048
    assert key.pubkey == "AAAA"


@pytest.mark.asyncio
async def test_list_queue_returns_items(settings: MailcowSettings) -> None:
    """list_queue must parse Postfix queue entries."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/mailq/all").mock(
            return_value=httpx.Response(
                200,
                json=[
                    {
                        "queue_id": "ABC123",
                        "arrival_time": 1715200000,
                        "message_size": 4096,
                        "sender": "a@b.com",
                        "recipients": ["c@d.com"],
                        "queue_name": "active",
                    }
                ],
            )
        )
        items = await client.list_queue()

    assert len(items) == 1
    assert items[0].queue_id == "ABC123"
    assert items[0].recipients == ["c@d.com"]


@pytest.mark.asyncio
async def test_flush_queue_sends_action(settings: MailcowSettings) -> None:
    """flush_queue must POST action=flush."""
    async with AdminClient(settings) as client, respx.mock() as router:
        route = router.post("https://mail.test/api/v1/edit/mailq").mock(
            return_value=httpx.Response(200, json={"msg": "ok"})
        )
        await client.flush_queue()
    assert b'"action":"flush"' in route.calls[0].request.content


@pytest.mark.asyncio
async def test_learn_spam_sends_payload(settings: MailcowSettings) -> None:
    """learn_spam must POST msgtype=spam with the raw message."""
    async with AdminClient(settings) as client, respx.mock() as router:
        route = router.post("https://mail.test/api/v1/edit/rspamd-spam-learn").mock(
            return_value=httpx.Response(200, json={"msg": "ok"})
        )
        await client.learn_spam("alice@example.com", b"Subject: spam\n\nbody")

    body = route.calls[0].request.content
    assert b'"msgtype":"spam"' in body
    assert b'"user":"alice@example.com"' in body
    assert b"Subject: spam" in body


@pytest.mark.asyncio
async def test_tail_log_returns_empty_list_on_null(settings: MailcowSettings) -> None:
    """tail_log must return [] when the server has no entries."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/logs/postfix/50").mock(
            return_value=httpx.Response(200, json=None)
        )
        rows = await client.tail_log("postfix", lines=50)
    assert rows == []


@pytest.mark.asyncio
async def test_server_500_raises_api_error(settings: MailcowSettings) -> None:
    """Any 5xx response must raise APIError with status_code populated."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/domain/all").mock(
            return_value=httpx.Response(500, json={"error": "boom"})
        )
        with pytest.raises(APIError) as exc:
            await client.list_domains()
    assert exc.value.status_code == 500


@pytest.mark.asyncio
async def test_transport_error_wraps_httpx_failure(settings: MailcowSettings) -> None:
    """Network-level failures must be re-raised as APIError."""
    async with AdminClient(settings) as client, respx.mock() as router:
        router.get("https://mail.test/api/v1/get/domain/all").mock(
            side_effect=httpx.ConnectError("connection refused")
        )
        with pytest.raises(APIError):
            await client.list_domains()
