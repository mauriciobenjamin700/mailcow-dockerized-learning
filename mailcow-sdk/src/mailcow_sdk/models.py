"""Pydantic schemas used across the SDK.

These models cover both REST resources (Admin API) and message-level objects
(IMAP/SMTP/Sieve). All collection fields default to an empty list per the
project convention; 404-style errors are reserved for single-resource lookups.
"""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class BaseSchema(BaseModel):
    """Base schema enabling attribute-style population and strict typing."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
        extra="ignore",
    )


class Domain(BaseSchema):
    """Mailcow-managed mail domain."""

    domain_name: str = Field(alias="domain")
    description: str = ""
    aliases: int = 0
    mailboxes: int = 0
    max_quota_for_mbox: int = 0
    max_quota_for_domain: int = 0
    active: bool = True
    relay_all_recipients: bool = False
    backupmx: bool = False
    rl_value: int | None = None
    rl_frame: str | None = None


class Mailbox(BaseSchema):
    """A user mailbox under a managed domain."""

    username: str
    name: str = ""
    domain: str = ""
    local_part: str = ""
    quota: int = 0
    quota_used: int = 0
    messages: int = 0
    active: bool = True
    last_imap_login: int | None = None
    last_pop3_login: int | None = None
    last_smtp_login: int | None = None
    tags: list[str] = Field(default_factory=list)


class Alias(BaseSchema):
    """Mail alias mapping one address to one or more goto targets."""

    id: int | None = None
    address: str
    goto: str
    domain: str = ""
    public_comment: str = ""
    private_comment: str = ""
    active: bool = True
    sogo_visible: bool = True


class DkimKey(BaseSchema):
    """DKIM signing key associated with a domain."""

    domain: str
    selector: str = "dkim"
    length: int = 2048
    pubkey: str = ""
    dns_txt: str = ""


class QueueItem(BaseSchema):
    """Postfix queue entry."""

    queue_id: str = Field(alias="queue_id")
    arrival_time: int
    message_size: int
    sender: str
    recipients: list[str] = Field(default_factory=list)
    queue_name: str = ""


class RspamdAction(StrEnum):
    """Final rspamd verdict for a scanned message."""

    NO_ACTION = "no action"
    GREYLIST = "greylist"
    ADD_HEADER = "add header"
    REWRITE_SUBJECT = "rewrite subject"
    SOFT_REJECT = "soft reject"
    REJECT = "reject"


class Attachment(BaseSchema):
    """Email attachment (decoded)."""

    filename: str
    content_type: str = "application/octet-stream"
    size: int = 0
    content: bytes = b""


class Message(BaseSchema):
    """A parsed email message retrieved from IMAP."""

    uid: str
    folder: str = "INBOX"
    subject: str = ""
    sender: str = ""
    recipients: list[str] = Field(default_factory=list)
    cc: list[str] = Field(default_factory=list)
    bcc: list[str] = Field(default_factory=list)
    reply_to: str | None = None
    message_id: str | None = None
    in_reply_to: str | None = None
    received_at: datetime | None = None
    body_text: str = ""
    body_html: str | None = None
    attachments: list[Attachment] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)
    headers: dict[str, Any] = Field(default_factory=dict)
    raw: bytes | None = None


class OutgoingMessage(BaseSchema):
    """A message to be sent via SMTP."""

    sender: EmailStr
    recipients: list[EmailStr] = Field(default_factory=list)
    cc: list[EmailStr] = Field(default_factory=list)
    bcc: list[EmailStr] = Field(default_factory=list)
    reply_to: EmailStr | None = None
    subject: str = ""
    body_text: str = ""
    body_html: str | None = None
    attachments: list[Attachment] = Field(default_factory=list)
    headers: dict[str, str] = Field(default_factory=dict)


class SieveScript(BaseSchema):
    """A ManageSieve filter script stored on the server."""

    name: str
    active: bool = False
    content: str = ""
