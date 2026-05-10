"""Application settings loaded from environment variables."""

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class MailcowSettings(BaseSettings):
    """Mailcow SDK configuration.

    Loaded from environment variables or a local .env file. All connection
    parameters used by the admin, inbox, sender and sieve clients live here.

    Attributes:
        base_url: Mailcow web base URL (used for the Admin REST API).
        api_key: Mailcow API key issued from the admin panel.
        host: Hostname used for IMAP, SMTP and ManageSieve connections.
        user: Mailbox username (full email address).
        password: Mailbox password.
        imap_port: IMAP over TLS port.
        smtp_port: SMTP submission port (STARTTLS by default).
        sieve_port: ManageSieve port.
        use_tls: Whether to negotiate TLS for IMAP/SMTP/Sieve connections.
        request_timeout: HTTP request timeout in seconds for the admin client.
        verify_ssl: Whether to verify TLS certificates.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="MAILCOW_",
        extra="ignore",
        case_sensitive=False,
        str_strip_whitespace=True,
    )

    base_url: str = Field(default="https://localhost")
    api_key: SecretStr = Field(default=SecretStr(""))

    host: str = Field(default="localhost")
    user: str = Field(default="")
    password: SecretStr = Field(default=SecretStr(""))
    imap_port: int = Field(default=993)
    smtp_port: int = Field(default=587)
    sieve_port: int = Field(default=4190)
    use_tls: bool = Field(default=True)

    request_timeout: float = Field(default=10.0)
    verify_ssl: bool = Field(default=True)
