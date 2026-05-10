"""Sender MIME-construction tests (no socket required)."""

import pytest

from mailcow_sdk import MailcowSettings, OutgoingMessage, SenderClient
from mailcow_sdk.exceptions import TransportError
from mailcow_sdk.models import Attachment


def test_build_mime_plain_text(settings: MailcowSettings) -> None:
    """A plain-text outgoing message must build a non-multipart MIME object."""
    sender = SenderClient(settings)
    msg = OutgoingMessage(
        sender="from@test.com",
        recipients=["to@test.com"],
        subject="hi",
        body_text="hello world",
    )
    mime = sender._build_mime(msg)

    assert mime["From"] == "from@test.com"
    assert mime["To"] == "to@test.com"
    assert mime["Subject"] == "hi"
    assert "hello world" in mime.get_content()
    assert not mime.is_multipart()


def test_build_mime_html_alternative(settings: MailcowSettings) -> None:
    """A message with HTML body must produce a multipart/alternative MIME."""
    sender = SenderClient(settings)
    msg = OutgoingMessage(
        sender="from@test.com",
        recipients=["to@test.com"],
        subject="hi",
        body_text="plain",
        body_html="<b>html</b>",
    )
    mime = sender._build_mime(msg)

    assert mime.is_multipart()
    payloads = [part.get_content_type() for part in mime.iter_parts()]
    assert "text/plain" in payloads
    assert "text/html" in payloads


def test_build_mime_with_attachment(settings: MailcowSettings) -> None:
    """Attachments must end up as separate MIME parts with the right filename."""
    sender = SenderClient(settings)
    msg = OutgoingMessage(
        sender="from@test.com",
        recipients=["to@test.com"],
        subject="report",
        body_text="see attached",
        attachments=[
            Attachment(
                filename="report.pdf",
                content_type="application/pdf",
                size=4,
                content=b"%PDF",
            )
        ],
    )
    mime = sender._build_mime(msg)

    filenames = [part.get_filename() for part in mime.walk() if part.get_filename()]
    assert "report.pdf" in filenames


def test_build_mime_cc_bcc_and_reply_to(settings: MailcowSettings) -> None:
    """CC, BCC and Reply-To must be wired into the MIME headers."""
    sender = SenderClient(settings)
    msg = OutgoingMessage(
        sender="from@test.com",
        recipients=["to@test.com"],
        cc=["cc@test.com"],
        bcc=["bcc@test.com"],
        reply_to="reply@test.com",
        subject="full",
        body_text="x",
    )
    mime = sender._build_mime(msg)

    assert mime["Cc"] == "cc@test.com"
    assert mime["Bcc"] == "bcc@test.com"
    assert mime["Reply-To"] == "reply@test.com"


def test_build_mime_custom_headers(settings: MailcowSettings) -> None:
    """Arbitrary headers passed in must end up in the MIME envelope."""
    sender = SenderClient(settings)
    msg = OutgoingMessage(
        sender="from@test.com",
        recipients=["to@test.com"],
        subject="hi",
        body_text="x",
        headers={"X-Mailcow-Tag": "newsletter"},
    )
    mime = sender._build_mime(msg)

    assert mime["X-Mailcow-Tag"] == "newsletter"


@pytest.mark.asyncio
async def test_send_without_connect_raises(settings: MailcowSettings) -> None:
    """Calling send() before connect() must raise TransportError."""
    sender = SenderClient(settings)
    msg = OutgoingMessage(
        sender="from@test.com",
        recipients=["to@test.com"],
        subject="hi",
        body_text="x",
    )
    with pytest.raises(TransportError):
        await sender.send(msg)
