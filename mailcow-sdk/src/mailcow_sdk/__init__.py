"""Async Python SDK for mailcow-dockerized.

Public API:
    MailcowClient: Top-level facade combining admin, inbox, sender and sieve clients.
    MailcowSettings: Pydantic-settings configuration loaded from env or .env file.

    AdminClient: REST API client (domains, mailboxes, aliases, DKIM, queue, logs, rspamd).
    InboxClient: Async IMAP client (read, search, move, flag, delete).
    SenderClient: Async SMTP client (send plain/HTML/multipart with attachments).
    SieveClient: ManageSieve client (list/upload/activate filter scripts).

    Schemas: Domain, Mailbox, Alias, Message, Attachment, SieveScript, DkimKey, QueueItem.
    Exceptions: MailcowError, AuthError, APIError, NotFoundError, ValidationError.
"""

from mailcow_sdk.admin import AdminClient
from mailcow_sdk.client import MailcowClient
from mailcow_sdk.config import MailcowSettings
from mailcow_sdk.exceptions import (
    APIError,
    AuthError,
    MailcowError,
    NotFoundError,
    ValidationError,
)
from mailcow_sdk.inbox import InboxClient
from mailcow_sdk.models import (
    Alias,
    Attachment,
    DkimKey,
    Domain,
    Mailbox,
    Message,
    OutgoingMessage,
    QueueItem,
    RspamdAction,
    SieveScript,
)
from mailcow_sdk.sender import SenderClient
from mailcow_sdk.sieve import SieveClient

__version__: str = "0.1.0"

__all__: list[str] = [
    "AdminClient",
    "Alias",
    "APIError",
    "Attachment",
    "AuthError",
    "DkimKey",
    "Domain",
    "InboxClient",
    "Mailbox",
    "MailcowClient",
    "MailcowError",
    "MailcowSettings",
    "Message",
    "NotFoundError",
    "OutgoingMessage",
    "QueueItem",
    "RspamdAction",
    "SenderClient",
    "SieveClient",
    "SieveScript",
    "ValidationError",
    "__version__",
]
