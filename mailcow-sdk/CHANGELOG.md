# Changelog

All notable changes to `mailcow-sdk` are documented here.

This project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
and uses the [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format.

## [Unreleased]

## [0.1.0] - 2026-05-10

### Added

- Initial public release.
- `MailcowClient` facade combining four async sub-clients.
- `AdminClient` — async REST client covering domains, mailboxes, aliases, DKIM,
  Postfix queue, rspamd spam/ham learning, container status, version and logs.
- `InboxClient` — async IMAP reader with folder listing, search, fetch + parse,
  flag manipulation, move/copy and delete (with optional expunge).
- `SenderClient` — async SMTP client with STARTTLS, multipart (text + HTML),
  attachments, custom headers and raw send.
- `SieveClient` — async ManageSieve client (optional `[sieve]` extra).
- Pydantic v2 schemas for every resource and message type.
- `MailcowSettings` powered by `pydantic-settings`, with env-prefix
  `MAILCOW_` and `.env` support.
- Typed exception hierarchy: `MailcowError`, `AuthError`, `APIError`,
  `NotFoundError`, `ValidationError`, `TransportError`.
- PEP 561 type marker (`py.typed`).
- Test suite covering 60+ cases (admin endpoints, config, exceptions, inbox
  parsing, sender MIME, sieve guard, facade).

[Unreleased]: https://github.com/mauriciobenjamin700/mailcow-dockerized-learning/compare/mailcow-sdk-v0.1.0...HEAD
[0.1.0]: https://github.com/mauriciobenjamin700/mailcow-dockerized-learning/releases/tag/mailcow-sdk-v0.1.0
