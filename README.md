# mailcow-dockerized-learning

Anotações de estudo e laboratório sobre o [mailcow-dockerized](https://github.com/mailcow/mailcow-dockerized) — stack completa de servidor de e-mail self-hosted baseada em Docker Compose.

> Este repositório **não é um fork**. É um espaço de aprendizado: notas, diagramas, experimentos com `docker-compose`, scripts auxiliares e checklists para subir, operar e diagnosticar um mailcow em ambiente próprio.

---

## O que é mailcow?

Mailcow é uma suíte de e-mail open-source que empacota Postfix, Dovecot, Rspamd, ClamAV, SOGo, Nginx, MariaDB, Redis, ACME e outros componentes em ~18 containers orquestrados via `docker-compose`. Substitui soluções proprietárias (Google Workspace, Microsoft 365) com soberania total sobre os dados.

- **Repositório oficial:** <https://github.com/mailcow/mailcow-dockerized>
- **Site:** <https://mailcow.email>
- **Documentação:** <https://docs.mailcow.email>
- **Licença upstream:** GPLv3

### Principais funcionalidades

- SMTP / IMAP / POP3 (Postfix + Dovecot)
- Webmail, calendário (CalDAV) e contatos (CardDAV) via SOGo
- Antispam (Rspamd) + antivírus (ClamAV) + análise de macros Office (Olefy)
- Painel administrativo web (PHP) com 2FA, gestão de domínios, mailboxes, aliases, quotas
- HTTPS automático via ACME (HTTP-01 e DNS-01)
- DKIM, SPF, DMARC, MTA-STS, TLS policy
- Replicação cold-standby
- Watchdog + netfilter (fail2ban-like) integrados

---

## Arquitetura resumida

```text
                      ┌─────────────────────────┐
   Internet ────────► │  netfilter (host mode)  │  ◄── banimento de IPs
                      └────────────┬────────────┘
                                   │
        ┌──────────────────────────┼──────────────────────────┐
        │                          │                          │
        ▼                          ▼                          ▼
   ┌─────────┐              ┌────────────┐             ┌─────────────┐
   │ postfix │              │   nginx    │             │   dovecot   │
   │  25/465 │◄── relay ───►│   80/443   │             │  143/993    │
   │   /587  │              └─────┬──────┘             │  110/995    │
   └────┬────┘                    │                    │  4190/19991 │
        │                         ▼                    └──────┬──────┘
        │                  ┌──────────────┐                   │
        │                  │   php-fpm    │                   │
        ▼                  │ (admin UI)   │                   │
   ┌─────────┐             └──────┬───────┘                   │
   │ rspamd  │                    │                           │
   └────┬────┘                    ▼                           │
        │                   ┌───────────┐                     │
        ▼                   │   sogo    │◄────────────────────┘
   ┌─────────┐              │ webmail   │
   │  clamd  │              └─────┬─────┘
   └─────────┘                    │
        ▲                         │
        │     ┌───────────────────┴───────────────────┐
        └─────┤              data plane               │
              │  mariadb · redis · memcached · unbound │
              └────────────────────────────────────────┘

Plano de controle:  acme · watchdog · dockerapi · ofelia · postfix-tlspol · olefy
```

Rede interna padrão: `172.22.1.0/24`.

---

## Pré-requisitos para rodar mailcow

| Requisito         | Mínimo recomendado                                          |
| ----------------- | ----------------------------------------------------------- |
| RAM               | 6 GB                                                        |
| CPU               | 2 vCPU                                                      |
| Disco             | 20 GB (sem dados) + espaço para caixas                      |
| SO                | Linux com Docker Engine + Compose v2                        |
| Porta 25 saída    | Liberada pelo provedor (ISP residencial costuma bloquear)   |
| DNS reverso (PTR) | Configurável no IP público                                  |
| Domínio           | Registros A/AAAA, MX, SPF, DKIM, DMARC sob seu controle     |

---

## Estrutura deste repositório de estudo

```text
mailcow-dockerized-learning/
├── README.md          # este arquivo
├── CLAUDE.md          # guia para sessões assistidas por Claude Code
├── docs/              # anotações, diagramas, runbooks
├── labs/              # experimentos com docker-compose
└── scripts/           # helpers de instalação, backup, diagnóstico
```

> Diretórios `docs/`, `labs/` e `scripts/` são criados sob demanda conforme o estudo avança.

---

## Roadmap de aprendizado

- [ ] Subir mailcow em VM local (Multipass / Vagrant / WSL2)
- [ ] Configurar DNS completo (MX, SPF, DKIM, DMARC, MTA-STS, TLSA)
- [ ] Habilitar ACME com DNS-01 (Cloudflare ou outro provedor)
- [ ] Documentar fluxo de envio: cliente → Postfix → Rspamd → ClamAV → entrega
- [ ] Documentar fluxo de recebimento: MX externo → Postfix → Rspamd → Dovecot
- [ ] Testar 2FA forçado no painel admin
- [ ] Implementar backup com `helper-scripts/backup_and_restore.sh`
- [ ] Simular failover cold-standby
- [ ] Investigar logs do watchdog e regras do netfilter
- [ ] Analisar `mailcow.conf` e principais overrides em `docker-compose.override.yml`

---

## Referências úteis

- Quickstart oficial: <https://docs.mailcow.email/getstarted/install/>
- Atualizações: <https://docs.mailcow.email/maintenance/update/>
- Backup/restore: <https://docs.mailcow.email/backup_restore/b_n_r-backup/>
- Postscreen/Rspamd: <https://docs.mailcow.email/post_installation/firststeps-rspamd/>
- Comunidade: Telegram `@mailcow`, fórum oficial

---

## Licença

Anotações próprias deste repositório são MIT.
O projeto upstream **mailcow-dockerized** permanece sob **GPLv3** — qualquer redistribuição de código ou imagem deve respeitar a licença original.
