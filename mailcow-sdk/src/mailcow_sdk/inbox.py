"""Async IMAP client for reading mailcow mailboxes.

Built on top of ``aioimaplib`` and the stdlib ``email`` parser. Returns
:class:`mailcow_sdk.models.Message` instances with parsed headers, decoded
bodies and attachments.
"""

from __future__ import annotations

import email
from collections.abc import AsyncIterator
from email.header import decode_header, make_header
from email.message import Message as PyMessage
from email.utils import getaddresses, parseaddr, parsedate_to_datetime
from types import TracebackType
from typing import Self

from aioimaplib import aioimaplib

from mailcow_sdk.config import MailcowSettings
from mailcow_sdk.exceptions import AuthError, TransportError
from mailcow_sdk.models import Attachment, Message


class InboxClient:
    """Async IMAP client.

    Supports folder listing, search, fetch (with full parsing), flag
    manipulation, copy/move and delete + expunge.
    """

    def __init__(self, settings: MailcowSettings) -> None:
        """Initialize the inbox client.

        Args:
            settings: Loaded SDK settings.
        """
        self.settings: MailcowSettings = settings
        self._client: aioimaplib.IMAP4_SSL | aioimaplib.IMAP4 | None = None
        self._selected_folder: str | None = None

    async def __aenter__(self) -> Self:
        """Open the IMAP connection on context entry."""
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Close the IMAP connection on context exit."""
        await self.close()

    async def connect(self) -> None:
        """Open the IMAP connection and authenticate."""
        if self.settings.use_tls:
            self._client = aioimaplib.IMAP4_SSL(
                host=self.settings.host, port=self.settings.imap_port
            )
        else:
            self._client = aioimaplib.IMAP4(host=self.settings.host, port=self.settings.imap_port)
        try:
            await self._client.wait_hello_from_server()
            response = await self._client.login(
                self.settings.user, self.settings.password.get_secret_value()
            )
        except Exception as exc:
            raise TransportError(f"IMAP connection failed: {exc}") from exc

        if response.result != "OK":
            raise AuthError(f"IMAP login failed: {response.result}")

    async def close(self) -> None:
        """Logout and close the underlying socket."""
        if self._client is None:
            return
        try:
            await self._client.logout()
        except Exception:  # noqa: BLE001 - best-effort close
            pass
        self._client = None

    async def list_folders(self) -> list[str]:
        """List all folders the mailbox exposes.

        Returns:
            Folder names (empty if the mailbox has none).
        """
        client = self._require_client()
        response = await client.list('""', "*")
        if response.result != "OK":
            return []
        names: list[str] = []
        for line in response.lines:
            decoded = line.decode() if isinstance(line, bytes) else line
            if '"' not in decoded:
                continue
            parts = decoded.split('"')
            if len(parts) >= 2:
                names.append(parts[-2])
        return names

    async def select(self, folder: str = "INBOX") -> int:
        """Select a folder for subsequent operations.

        Args:
            folder: Folder name.

        Returns:
            The number of messages in the folder.
        """
        client = self._require_client()
        response = await client.select(folder)
        if response.result != "OK":
            raise TransportError(f"Cannot select folder {folder}: {response.result}")
        self._selected_folder = folder
        try:
            return int(response.lines[0])
        except (IndexError, ValueError):
            return 0

    async def search(self, criteria: str = "ALL", folder: str = "INBOX") -> list[str]:
        """Search messages in a folder.

        Args:
            criteria: IMAP search criteria (e.g. ``UNSEEN``, ``FROM "alice"``).
            folder: Folder to search in.

        Returns:
            A list of matching UIDs (strings). Empty if no match.
        """
        await self.select(folder)
        client = self._require_client()
        response = await client.uid_search(criteria)
        if response.result != "OK" or not response.lines:
            return []
        raw = response.lines[0]
        decoded = raw.decode() if isinstance(raw, bytes) else raw
        return decoded.split()

    async def fetch(self, uid: str, folder: str = "INBOX") -> Message | None:
        """Fetch and parse a single message by UID.

        Args:
            uid: IMAP UID of the message.
            folder: Folder the UID lives in.

        Returns:
            A parsed Message, or ``None`` if the UID does not exist.
        """
        await self.select(folder)
        client = self._require_client()
        response = await client.uid("fetch", uid, "(RFC822 FLAGS)")
        if response.result != "OK":
            return None

        raw_bytes = _extract_rfc822(response.lines)
        if raw_bytes is None:
            return None

        flags = _extract_flags(response.lines)
        return _parse_message(uid, folder, raw_bytes, flags)

    async def iter_messages(
        self,
        folder: str = "INBOX",
        criteria: str = "UNSEEN",
        limit: int | None = None,
    ) -> AsyncIterator[Message]:
        """Iterate over messages matching a criteria.

        Args:
            folder: Folder to read from.
            criteria: IMAP search criteria.
            limit: Optional cap on the number of messages yielded.

        Yields:
            Parsed Message instances.
        """
        uids = await self.search(criteria, folder=folder)
        if limit is not None:
            uids = uids[:limit]
        for uid in uids:
            message = await self.fetch(uid, folder=folder)
            if message is not None:
                yield message

    async def mark_seen(self, uid: str) -> None:
        """Mark a message as read.

        Args:
            uid: IMAP UID.
        """
        await self._store_flag(uid, "+FLAGS", "\\Seen")

    async def mark_unseen(self, uid: str) -> None:
        """Mark a message as unread.

        Args:
            uid: IMAP UID.
        """
        await self._store_flag(uid, "-FLAGS", "\\Seen")

    async def flag(self, uid: str, flag_name: str) -> None:
        """Add an arbitrary flag to a message.

        Args:
            uid: IMAP UID.
            flag_name: Flag to add (e.g. ``\\Flagged``).
        """
        await self._store_flag(uid, "+FLAGS", flag_name)

    async def move(self, uid: str, target_folder: str) -> None:
        """Move a message to another folder using IMAP MOVE.

        Args:
            uid: IMAP UID.
            target_folder: Destination folder.
        """
        client = self._require_client()
        await client.uid("move", uid, target_folder)

    async def copy(self, uid: str, target_folder: str) -> None:
        """Copy a message to another folder.

        Args:
            uid: IMAP UID.
            target_folder: Destination folder.
        """
        client = self._require_client()
        await client.uid("copy", uid, target_folder)

    async def delete(self, uid: str, expunge: bool = True) -> None:
        """Delete a message.

        Args:
            uid: IMAP UID.
            expunge: Whether to expunge immediately after marking deleted.
        """
        await self._store_flag(uid, "+FLAGS", "\\Deleted")
        if expunge:
            client = self._require_client()
            await client.expunge()

    async def _store_flag(self, uid: str, op: str, flag_name: str) -> None:
        """Issue an IMAP UID STORE for flag changes."""
        client = self._require_client()
        await client.uid("store", uid, op, f"({flag_name})")

    def _require_client(self) -> aioimaplib.IMAP4 | aioimaplib.IMAP4_SSL:
        """Return the underlying client or raise if not connected."""
        if self._client is None:
            raise TransportError("IMAP client is not connected. Call connect() first.")
        return self._client


def _extract_rfc822(lines: list[bytes]) -> bytes | None:
    """Pull the raw RFC822 payload out of an aioimaplib fetch response."""
    for index, line in enumerate(lines):
        if isinstance(line, (bytes, bytearray)) and line.startswith(b"*") and b"FETCH" in line:
            if index + 1 < len(lines):
                payload = lines[index + 1]
                if isinstance(payload, (bytes, bytearray)):
                    return bytes(payload)
    return None


def _extract_flags(lines: list[bytes]) -> list[str]:
    """Pull IMAP flags out of an aioimaplib fetch response."""
    for line in lines:
        decoded = line.decode(errors="ignore") if isinstance(line, (bytes, bytearray)) else line
        if "FLAGS" not in decoded:
            continue
        start = decoded.find("FLAGS (")
        if start < 0:
            continue
        end = decoded.find(")", start)
        if end < 0:
            continue
        chunk = decoded[start + len("FLAGS (") : end].strip()
        if not chunk:
            return []
        return chunk.split()
    return []


def _parse_message(uid: str, folder: str, raw: bytes, flags: list[str]) -> Message:
    """Parse a raw RFC822 byte string into a :class:`Message`."""
    parsed: PyMessage = email.message_from_bytes(raw)

    subject = _decode_header(parsed.get("Subject", ""))
    sender = _decode_address(parsed.get("From", ""))
    recipients = _decode_address_list(parsed.get_all("To", []))
    cc = _decode_address_list(parsed.get_all("Cc", []))
    bcc = _decode_address_list(parsed.get_all("Bcc", []))
    reply_to = _decode_address(parsed.get("Reply-To", "")) or None
    message_id = parsed.get("Message-ID") or None
    in_reply_to = parsed.get("In-Reply-To") or None

    received_at = None
    date_header = parsed.get("Date")
    if date_header:
        try:
            received_at = parsedate_to_datetime(date_header)
        except (TypeError, ValueError):
            received_at = None

    body_text, body_html, attachments = _extract_bodies(parsed)
    headers: dict[str, str] = {key: str(value) for key, value in parsed.items()}

    return Message(
        uid=uid,
        folder=folder,
        subject=subject,
        sender=sender,
        recipients=recipients,
        cc=cc,
        bcc=bcc,
        reply_to=reply_to,
        message_id=message_id,
        in_reply_to=in_reply_to,
        received_at=received_at,
        body_text=body_text,
        body_html=body_html,
        attachments=attachments,
        flags=flags,
        headers=headers,
        raw=raw,
    )


def _decode_header(value: str) -> str:
    """Decode a possibly RFC2047-encoded header value."""
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:  # noqa: BLE001 - never blow up on a header
        return value


def _decode_address(value: str) -> str:
    """Decode and normalize a single From/Reply-To address."""
    if not value:
        return ""
    name, addr = parseaddr(_decode_header(value))
    return addr or name


def _decode_address_list(values: list[str]) -> list[str]:
    """Decode and flatten a list of address headers."""
    decoded: list[str] = []
    for raw in values:
        for _name, addr in getaddresses([_decode_header(raw)]):
            if addr:
                decoded.append(addr)
    return decoded


def _extract_bodies(
    parsed: PyMessage,
) -> tuple[str, str | None, list[Attachment]]:
    """Extract text body, HTML body and attachments from a parsed message."""
    text_body: str = ""
    html_body: str | None = None
    attachments: list[Attachment] = []

    for part in parsed.walk():
        if part.is_multipart():
            continue
        disposition = (part.get("Content-Disposition") or "").lower()
        content_type = part.get_content_type()
        filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""

        if filename or "attachment" in disposition:
            attachments.append(
                Attachment(
                    filename=_decode_header(filename or "unknown"),
                    content_type=content_type,
                    size=len(payload),
                    content=payload,
                )
            )
            continue

        if content_type == "text/plain" and not text_body:
            text_body = _bytes_to_str(payload, part.get_content_charset())
        elif content_type == "text/html" and html_body is None:
            html_body = _bytes_to_str(payload, part.get_content_charset())

    return text_body, html_body, attachments


def _bytes_to_str(payload: bytes, charset: str | None) -> str:
    """Decode a bytes payload using the part's charset (fallback to utf-8)."""
    try:
        return payload.decode(charset or "utf-8", errors="replace")
    except LookupError:
        return payload.decode("utf-8", errors="replace")
