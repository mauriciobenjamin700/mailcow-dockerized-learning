# mailcow-sdk

[![PyPI](https://img.shields.io/pypi/v/mailcow-sdk.svg)](https://pypi.org/project/mailcow-sdk/)
[![Python Versions](https://img.shields.io/pypi/pyversions/mailcow-sdk.svg)](https://pypi.org/project/mailcow-sdk/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Typed](https://img.shields.io/pypi/types/mailcow-sdk.svg)](https://pypi.org/project/mailcow-sdk/)

SDK Python **async** para interagir com toda a stack [mailcow-dockerized](https://github.com/mailcow/mailcow-dockerized): API administrativa REST, IMAP, SMTP e ManageSieve.

> Pacote distribuído como parte do repositório de estudo [`mailcow-dockerized-learning`](../README.md).

## Recursos

| Canal            | Cliente         | Cobertura                                                                                  |
| ---------------- | --------------- | ------------------------------------------------------------------------------------------ |
| REST (Admin API) | `AdminClient`   | Domínios, mailboxes, aliases, DKIM, fila Postfix, learn spam/ham, logs, status, version    |
| IMAP             | `InboxClient`   | Listar pastas, buscar, ler (com parsing MIME), marcar (seen/flagged), mover, copiar, deletar |
| SMTP             | `SenderClient`  | Enviar texto, HTML, multipart e anexos via STARTTLS                                        |
| ManageSieve      | `SieveClient`   | Listar, baixar, enviar, ativar e deletar scripts (extra `[sieve]`)                         |

## Instalação

A partir do PyPI:

```bash
pip install mailcow-sdk
# com suporte a ManageSieve
pip install "mailcow-sdk[sieve]"
```

Em modo desenvolvimento (este repo):

```bash
pip install -e "./mailcow-sdk[dev,sieve]"
```

## Configuração

Copie `.env.example` para `.env` e ajuste:

```env
MAILCOW_BASE_URL=https://mail.example.com
MAILCOW_API_KEY=...
MAILCOW_HOST=mail.example.com
MAILCOW_USER=alice@example.com
MAILCOW_PASSWORD=...
```

Ou injete em código:

```python
from pydantic import SecretStr
from mailcow_sdk import MailcowSettings, MailcowClient

settings = MailcowSettings(
    base_url="https://mail.example.com",
    api_key=SecretStr("..."),
    host="mail.example.com",
    user="alice@example.com",
    password=SecretStr("..."),
)
client = MailcowClient(settings)
```

## Uso rápido

```python
import asyncio

from mailcow_sdk import MailcowClient, OutgoingMessage


async def main() -> None:
    """Demonstrate the full SDK surface."""
    async with MailcowClient() as mc:
        # Admin REST
        version = await mc.admin.version()
        domains = await mc.admin.list_domains()
        await mc.admin.add_mailbox("bob", "example.com", password="s3cret!", quota=1024)

        # Read recent unread messages
        async for msg in mc.inbox.iter_messages(folder="INBOX", criteria="UNSEEN", limit=10):
            print(msg.subject, msg.sender)
            await mc.inbox.mark_seen(msg.uid)

        # Send a reply
        await mc.sender.send(
            OutgoingMessage(
                sender="alice@example.com",
                recipients=["bob@example.com"],
                subject="Olá Bob",
                body_text="Conta criada com sucesso.",
                body_html="<p>Conta criada com <b>sucesso</b>.</p>",
            )
        )

        # Sieve filter (extra [sieve])
        await mc.sieve.upload_script(
            "auto-archive",
            'require ["fileinto"];\nif header :contains "Subject" "newsletter" { fileinto "Archive"; }',
        )
        await mc.sieve.activate_script("auto-archive")


asyncio.run(main())
```

## API pública

```python
from mailcow_sdk import (
    # Facade
    MailcowClient,
    # Sub-clients
    AdminClient,
    InboxClient,
    SenderClient,
    SieveClient,
    # Settings
    MailcowSettings,
    # Schemas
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
    # Exceptions
    MailcowError,
    AuthError,
    APIError,
    NotFoundError,
    ValidationError,
)
```

## Estrutura

```text
mailcow-sdk/
├── pyproject.toml
├── README.md
├── LICENSE
├── CHANGELOG.md
├── PUBLISHING.md
├── .env.example
├── .github/workflows/
│   ├── ci.yml
│   └── publish.yml
├── src/mailcow_sdk/
│   ├── __init__.py
│   ├── py.typed             # PEP 561 marker
│   ├── client.py            # MailcowClient (facade)
│   ├── config.py            # MailcowSettings
│   ├── exceptions.py
│   ├── models.py            # Pydantic v2 schemas
│   ├── admin.py             # AdminClient (REST)
│   ├── inbox.py             # InboxClient (IMAP)
│   ├── sender.py            # SenderClient (SMTP)
│   └── sieve.py             # SieveClient (ManageSieve)
└── tests/
    ├── conftest.py
    ├── test_admin.py
    ├── test_admin_endpoints.py
    ├── test_client.py
    ├── test_config.py
    ├── test_exceptions.py
    ├── test_inbox_client.py
    ├── test_inbox_parsing.py
    ├── test_models.py
    ├── test_sender_mime.py
    └── test_sieve.py
```

## Convenções

- Python 3.11+.
- 100% async (`httpx.AsyncClient`, `aioimaplib`, `aiosmtplib`).
- Tipagem completa, marker `py.typed` (PEP 561).
- Docstrings em inglês, padrão Google.
- Pydantic v2 em todos os DTOs.
- Coleções vazias retornam `[]`; `NotFoundError` apenas em lookups unitários.
- Aspas duplas em todas as strings.

## Testes

```bash
pip install -e ".[dev]"
pytest -v
```

Os testes da Admin API usam `respx` para mockar `httpx`. Testes de IMAP/SMTP/Sieve dependem de stack real e são opcionais — rode contra um mailcow local subido em `labs/`.

## Publicação

Veja [`PUBLISHING.md`](PUBLISHING.md) para o procedimento completo de release.

Resumido:

```bash
# 1. Bump versão em src/mailcow_sdk/__init__.py e pyproject.toml
# 2. Atualizar CHANGELOG.md
# 3. Commit + tag
git tag mailcow-sdk-v0.1.0
git push origin mailcow-sdk-v0.1.0
# Workflow publish.yml dispara automaticamente e publica no PyPI via Trusted Publisher
```

## Roadmap

- [ ] Cobertura completa dos endpoints menos comuns (transports, rate limiting, BCC maps).
- [ ] Streaming de anexos grandes (sem carregar tudo em memória).
- [ ] OAuth2 quando mailcow estabilizar o suporte.
- [ ] Webhook receiver (Rspamd → callback async).
- [ ] CLI baseada em `typer`.

## Licença

[MIT](LICENSE).
