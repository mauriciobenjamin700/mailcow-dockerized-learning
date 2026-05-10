"""Tests for the IMAP message-parsing helpers."""

from email.message import EmailMessage

from mailcow_sdk.inbox import (
    _bytes_to_str,
    _decode_address,
    _decode_address_list,
    _decode_header,
    _extract_bodies,
    _extract_flags,
    _extract_rfc822,
    _parse_message,
)


def _make_raw_email(
    *,
    subject: str = "Hello",
    sender: str = "alice@example.com",
    to: str = "bob@example.com",
    cc: str | None = None,
    text: str = "plain body",
    html: str | None = None,
    attachment: bytes | None = None,
    attachment_name: str = "file.txt",
) -> bytes:
    """Build a deterministic RFC822 byte string."""
    mime = EmailMessage()
    mime["From"] = sender
    mime["To"] = to
    if cc:
        mime["Cc"] = cc
    mime["Subject"] = subject
    mime["Date"] = "Mon, 12 May 2025 10:00:00 +0000"
    mime.set_content(text)
    if html:
        mime.add_alternative(html, subtype="html")
    if attachment is not None:
        mime.add_attachment(
            attachment,
            maintype="application",
            subtype="octet-stream",
            filename=attachment_name,
        )
    return bytes(mime)


def test_decode_header_handles_plain_ascii() -> None:
    """Plain ASCII headers must round-trip unchanged."""
    assert _decode_header("Hello") == "Hello"


def test_decode_header_handles_utf8_encoded() -> None:
    """RFC2047-encoded headers must be decoded."""
    encoded = "=?utf-8?B?b2zDoQ==?="  # "olá"
    assert _decode_header(encoded) == "olá"


def test_decode_header_empty_returns_empty() -> None:
    """Empty input must produce an empty string."""
    assert _decode_header("") == ""


def test_decode_address_strips_name() -> None:
    """The address-only form must be returned."""
    assert _decode_address('"Alice" <alice@example.com>') == "alice@example.com"


def test_decode_address_list_collects_multiple() -> None:
    """Multiple comma-separated recipients must all be returned."""
    result = _decode_address_list(["a@x.com, b@y.com"])
    assert result == ["a@x.com", "b@y.com"]


def test_decode_address_list_skips_empty_entries() -> None:
    """Empty headers must produce no entries."""
    assert _decode_address_list([]) == []


def test_bytes_to_str_falls_back_to_utf8_on_unknown_charset() -> None:
    """Unknown charsets must not blow up — fall back to utf-8."""
    assert _bytes_to_str("olá".encode("utf-8"), "made-up-charset") == "olá"


def test_extract_flags_parses_flags_block() -> None:
    """Flags must be split out of an IMAP fetch response."""
    lines = [b'1 FETCH (FLAGS (\\Seen \\Flagged) UID 100)']
    assert _extract_flags(lines) == ["\\Seen", "\\Flagged"]


def test_extract_flags_returns_empty_when_missing() -> None:
    """Missing flags block must yield []."""
    assert _extract_flags([b"random line"]) == []


def test_extract_rfc822_pulls_body_from_aioimap_lines() -> None:
    """The RFC822 payload must be located on the line after the FETCH header."""
    lines = [
        b"* 1 FETCH (UID 100 RFC822 {26}",
        b"Subject: hi\r\n\r\nbody\r\n",
        b")",
    ]
    raw = _extract_rfc822(lines)
    assert raw is not None
    assert b"Subject: hi" in raw


def test_extract_bodies_text_only() -> None:
    """A plain-text message must yield body_text and no html/attachments."""
    raw = _make_raw_email(text="just text")
    import email

    parsed = email.message_from_bytes(raw)
    text, html, attachments = _extract_bodies(parsed)

    assert "just text" in text
    assert html is None
    assert attachments == []


def test_extract_bodies_multipart_with_attachment() -> None:
    """A multipart message must expose html alternative and attachments."""
    raw = _make_raw_email(
        text="plain body",
        html="<p>hello</p>",
        attachment=b"file-data",
        attachment_name="report.bin",
    )
    import email

    parsed = email.message_from_bytes(raw)
    text, html, attachments = _extract_bodies(parsed)

    assert "plain body" in text
    assert html is not None
    assert "<p>hello</p>" in html
    assert len(attachments) == 1
    assert attachments[0].filename == "report.bin"
    assert attachments[0].content == b"file-data"
    assert attachments[0].size == len(b"file-data")


def test_parse_message_full_roundtrip() -> None:
    """_parse_message must populate every relevant field."""
    raw = _make_raw_email(
        subject="Olá",
        sender="alice@example.com",
        to="bob@example.com",
        cc="carol@example.com",
        text="hi",
        html="<b>hi</b>",
    )

    msg = _parse_message(uid="42", folder="INBOX", raw=raw, flags=["\\Seen"])

    assert msg.uid == "42"
    assert msg.folder == "INBOX"
    assert msg.subject == "Olá"
    assert msg.sender == "alice@example.com"
    assert "bob@example.com" in msg.recipients
    assert "carol@example.com" in msg.cc
    assert msg.body_text.startswith("hi")
    assert msg.body_html is not None
    assert msg.flags == ["\\Seen"]
    assert msg.received_at is not None
    assert msg.received_at.year == 2025
    assert msg.raw == raw
