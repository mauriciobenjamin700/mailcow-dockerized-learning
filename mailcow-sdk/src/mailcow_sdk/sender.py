"""Async SMTP client built on top of ``aiosmtplib``.

Handles plain text, HTML and multipart messages with attachments. Negotiates
STARTTLS when ``use_tls`` is enabled.
"""

from email.message import EmailMessage
from types import TracebackType
from typing import Self

import aiosmtplib

from mailcow_sdk.config import MailcowSettings
from mailcow_sdk.exceptions import AuthError, TransportError
from mailcow_sdk.models import OutgoingMessage


class SenderClient:
    """Async SMTP submission client."""

    def __init__(self, settings: MailcowSettings) -> None:
        """Initialize the sender client.

        Args:
            settings: Loaded SDK settings.
        """
        self.settings: MailcowSettings = settings
        self._client: aiosmtplib.SMTP | None = None

    async def __aenter__(self) -> Self:
        """Open the SMTP connection on context entry."""
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Close the SMTP connection on context exit."""
        await self.close()

    async def connect(self) -> None:
        """Open the SMTP connection and authenticate."""
        self._client = aiosmtplib.SMTP(
            hostname=self.settings.host,
            port=self.settings.smtp_port,
            start_tls=False,
            use_tls=False,
            validate_certs=self.settings.verify_ssl,
        )
        try:
            await self._client.connect()
            if self.settings.use_tls:
                await self._client.starttls(validate_certs=self.settings.verify_ssl)
            await self._client.login(
                self.settings.user, self.settings.password.get_secret_value()
            )
        except aiosmtplib.SMTPAuthenticationError as exc:
            raise AuthError(f"SMTP login failed: {exc}") from exc
        except aiosmtplib.SMTPException as exc:
            raise TransportError(f"SMTP connection failed: {exc}") from exc

    async def close(self) -> None:
        """Close the SMTP connection."""
        if self._client is None:
            return
        try:
            await self._client.quit()
        except aiosmtplib.SMTPException:
            pass
        self._client = None

    async def send(self, message: OutgoingMessage) -> dict[str, tuple[int, str]]:
        """Send a structured message.

        Args:
            message: Validated outgoing message payload.

        Returns:
            Per-recipient SMTP server reply mapping.
        """
        client = self._require_client()
        mime = self._build_mime(message)
        try:
            response = await client.send_message(mime)
        except aiosmtplib.SMTPException as exc:
            raise TransportError(f"SMTP send failed: {exc}") from exc
        return response[0]

    async def send_raw(
        self,
        sender: str,
        recipients: list[str],
        raw_message: bytes,
    ) -> dict[str, tuple[int, str]]:
        """Send a pre-built raw RFC822 message.

        Args:
            sender: Envelope sender address.
            recipients: List of envelope recipient addresses.
            raw_message: Raw RFC822 message bytes.

        Returns:
            Per-recipient SMTP server reply mapping.
        """
        client = self._require_client()
        try:
            response = await client.sendmail(sender, recipients, raw_message)
        except aiosmtplib.SMTPException as exc:
            raise TransportError(f"SMTP send failed: {exc}") from exc
        return response[0]

    def _build_mime(self, message: OutgoingMessage) -> EmailMessage:
        """Build an :class:`email.message.EmailMessage` from a model."""
        mime = EmailMessage()
        mime["From"] = message.sender
        if message.recipients:
            mime["To"] = ", ".join(message.recipients)
        if message.cc:
            mime["Cc"] = ", ".join(message.cc)
        if message.bcc:
            mime["Bcc"] = ", ".join(message.bcc)
        if message.reply_to:
            mime["Reply-To"] = message.reply_to
        mime["Subject"] = message.subject

        for key, value in message.headers.items():
            mime[key] = value

        if message.body_html:
            mime.set_content(message.body_text or "")
            mime.add_alternative(message.body_html, subtype="html")
        else:
            mime.set_content(message.body_text or "")

        for attachment in message.attachments:
            maintype, _, subtype = attachment.content_type.partition("/")
            mime.add_attachment(
                attachment.content,
                maintype=maintype or "application",
                subtype=subtype or "octet-stream",
                filename=attachment.filename,
            )

        return mime

    def _require_client(self) -> aiosmtplib.SMTP:
        """Return the underlying client or raise if not connected."""
        if self._client is None:
            raise TransportError("SMTP client is not connected. Call connect() first.")
        return self._client
