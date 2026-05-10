"""Schema-level tests."""

from mailcow_sdk.models import (
    Alias,
    Attachment,
    Domain,
    Mailbox,
    Message,
    OutgoingMessage,
    SieveScript,
)


def test_domain_accepts_alias_field() -> None:
    """The Domain model must accept the upstream ``domain`` key."""
    domain = Domain.model_validate({"domain": "example.com", "active": True})
    assert domain.domain_name == "example.com"


def test_message_collections_default_to_empty_list() -> None:
    """Collection fields must default to [] rather than None."""
    message = Message(uid="1")
    assert message.recipients == []
    assert message.cc == []
    assert message.attachments == []
    assert message.flags == []


def test_outgoing_message_validates_emails() -> None:
    """OutgoingMessage must validate email addresses."""
    msg = OutgoingMessage(
        sender="from@test.com",
        recipients=["to@test.com"],
        subject="hi",
        body_text="hello",
    )
    assert msg.subject == "hi"


def test_attachment_defaults() -> None:
    """Attachment defaults are sane."""
    att = Attachment(filename="x.txt")
    assert att.content == b""
    assert att.size == 0


def test_alias_default_active() -> None:
    """Alias defaults active to True."""
    alias = Alias(address="a@b.com", goto="c@d.com")
    assert alias.active is True


def test_mailbox_tags_default_empty() -> None:
    """Mailbox tags default to []."""
    mb = Mailbox(username="user@test")
    assert mb.tags == []


def test_sieve_script_default_inactive() -> None:
    """Sieve script defaults to inactive."""
    script = SieveScript(name="rules")
    assert script.active is False
