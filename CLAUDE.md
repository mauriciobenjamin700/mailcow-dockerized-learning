# CLAUDE.md

Guia para sessões assistidas por Claude Code neste repositório.

## Propósito do repositório

Este é um repositório de **estudo** sobre o projeto upstream [mailcow-dockerized](https://github.com/mailcow/mailcow-dockerized). Não é um fork, não é produção, não é uma API.

O objetivo é entender, documentar e experimentar com a stack mailcow:

- Subir o mailcow em ambientes de laboratório (VM, WSL2, servidor pessoal).
- Documentar fluxos internos (envio, recebimento, antispam, antivírus, ACME).
- Escrever runbooks de operação (backup, restore, upgrade, troubleshooting).
- Criar scripts auxiliares de diagnóstico e automação.

Portanto, as convenções gerais do CLAUDE.md global do usuário (FastAPI / SQLAlchemy / Pydantic) **não se aplicam aqui**. Este projeto não tem código de aplicação Python; é majoritariamente documentação Markdown, YAML do Compose e shell scripts.

## Stack alvo de estudo

- **Orquestração:** Docker Engine + Docker Compose v2
- **Componentes upstream:** Postfix, Dovecot, Rspamd, ClamAV, SOGo, Nginx, MariaDB, Redis, Memcached, Unbound, Olefy, ACME, Watchdog, Netfilter, Dockerapi, Ofelia, Postfix-TLSPol
- **Linguagens encontradas no upstream:** PHP (admin UI), JavaScript, Twig (templates), Lua (Rspamd), Shell, Python

## Convenções deste repositório

### Documentação (Markdown)

- Escrever em **português (PT-BR)**.
- Usar diagramas ASCII simples quando possível; preferir Mermaid apenas se já houver renderer.
- Cada runbook deve conter: objetivo, pré-requisitos, passos, validação, rollback.
- Referenciar sempre a documentação oficial (<https://docs.mailcow.email>) com link, não copiar trechos longos.

### Shell scripts

- `#!/usr/bin/env bash`
- `set -euo pipefail` no topo.
- Variáveis em `UPPER_SNAKE_CASE`.
- Funções em `snake_case`.
- Comentários em português, curtos, explicando o **porquê** — não o **o quê**.
- Validar pré-requisitos (`command -v docker`, permissões) antes de executar ações destrutivas.

### YAML (Docker Compose)

- Indentação 2 espaços.
- Versões de imagens **fixadas** (nunca `latest`) ao espelhar exemplos do upstream.
- Quando criar `docker-compose.override.yml` para experimentos, documentar no arquivo o motivo de cada override em comentário acima do bloco.

### Estrutura sugerida

```text
mailcow-dockerized-learning/
├── README.md
├── CLAUDE.md
├── docs/
│   ├── arquitetura.md
│   ├── fluxo-envio.md
│   ├── fluxo-recebimento.md
│   ├── acme-dns01.md
│   └── runbooks/
│       ├── backup.md
│       ├── restore.md
│       └── upgrade.md
├── labs/
│   └── lab-XX-<assunto>/
│       ├── README.md
│       └── docker-compose.yml
└── scripts/
    ├── check-dns.sh
    ├── tail-logs.sh
    └── ...
```

Criar subdiretórios **apenas quando houver conteúdo concreto** para colocar dentro. Não criar pastas vazias preventivamente.

## O que evitar

- **Não clonar o repositório upstream dentro deste diretório.** Se precisar de um arquivo de referência, citar o caminho dentro do repo oficial (`mailcow/mailcow-dockerized:data/conf/...`) ou usar `gh api` / `WebFetch`.
- **Não escrever `docker-compose.yml` que pretenda substituir o oficial.** Overrides e experimentos vão em `labs/`.
- **Não inventar versões de imagens.** Sempre verificar a release mais recente no upstream antes de fixar tags.
- **Não tratar este projeto como uma API FastAPI.** Ignorar a estrutura `src/api/routers/...` do CLAUDE.md global.
- **Não criar arquivos `.md` desnecessários.** Documentação curta cabe no README; só fragmentar quando o conteúdo justificar.

## Comandos úteis durante o estudo

```bash
# Verificar versão mais recente do mailcow upstream
gh release view --repo mailcow/mailcow-dockerized

# Inspecionar docker-compose.yml oficial sem clonar
gh api repos/mailcow/mailcow-dockerized/contents/docker-compose.yml --jq '.content' | base64 -d

# Listar serviços de um compose local
docker compose config --services

# Acompanhar logs de um serviço específico
docker compose logs -f postfix-mailcow

# Estado de saúde de todos os containers
docker compose ps --format 'table {{.Name}}\t{{.Status}}'
```

## Quando assistir o usuário

- **Perguntas conceituais sobre mailcow:** responder direto, com referência ao upstream quando aplicável.
- **Pedidos de runbook/documentação:** seguir a estrutura sugerida acima, em PT-BR.
- **Pedidos de script:** validar pré-requisitos, usar `set -euo pipefail`, comentar o porquê.
- **Pedidos de laboratório:** criar diretório `labs/lab-XX-<assunto>/` com `README.md` próprio explicando objetivo, setup e checklist de validação.

## Fora do escopo

- Reescrever componentes do mailcow.
- Patches no código upstream (PRs devem ir direto ao repositório oficial).
- Configurações de produção sem isolar como exemplo de laboratório.

## Idioma

- Documentação e comentários: **português**.
- Identificadores de código (variáveis, funções, arquivos): **inglês**.
- Mensagens de commit: **inglês**, formato conventional commits (`docs:`, `feat:`, `fix:`, `chore:`).
