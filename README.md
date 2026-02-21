# Bronze Digital FTE — Personal AI Employee

A **local-first, Human-in-the-Loop AI employee** built with Claude Code, Python, and an Obsidian vault. All state lives in plain Markdown files you can read and edit yourself.

This is the **Bronze tier** implementation of the *Hackathon 0: Building Autonomous FTEs in 2026* blueprint.

---

## Project Overview

The Bronze FTE watches a folder on your filesystem, materialises every new file as a structured ActionFile, then lets Claude reason about it, generate a PlanFile, and route items to `Done/` or `Pending_Approval/` — depending on whether human sign-off is required.

```
You drop a file       Claude reads &       Human approves or
into Inbox/    ──▶    triages it     ──▶   rejects if sensitive
                        │                        │
                        ▼                        ▼
                  Needs_Action/         Pending_Approval/
                        │                        │
                        ▼                        ▼
                     Plans/               Approved/ | Rejected/
                        │
                        ▼
                      Done/
```

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.13+ | <https://python.org/downloads> |
| uv | latest | `pip install uv` or `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Node.js | 24+ LTS | <https://nodejs.org> (required for PM2) |
| PM2 | latest | `npm install -g pm2` |
| Obsidian | 1.10.6+ | <https://obsidian.md/download> |
| Claude Code | latest | `npm install -g @anthropic/claude-code` |

---

## Quick Start

> Full walkthrough: see [`specs/001-bronze-digital-fte/quickstart.md`](specs/001-bronze-digital-fte/quickstart.md)

### 1. Install dependencies

```bash
uv venv
source .venv/Scripts/activate   # Windows (Cygwin/bash)
# source .venv/bin/activate     # macOS/Linux
uv pip install watchdog python-dotenv
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env: set VAULT_PATH to an absolute path
```

### 3. Set up the vault

Open Claude Code in this directory and run:

```
/setup-vault
```

### 4. Start the watcher

```bash
pm2 start pm2.config.js
pm2 save
```

### 5. Run the AI processing cycle

```
/triage-inbox
/process-vault
```

---

## Agent Skills Reference

| Command | Purpose | Reads | Writes |
|---------|---------|-------|--------|
| `/setup-vault` | Initialise vault folder structure and template files | `.env` | `vault/` folders, `Dashboard.md`, `Company_Handbook.md`, `Logs/` |
| `/triage-inbox` | Classify all ActionFiles in `Needs_Action/` and update Dashboard | `Needs_Action/*.md`, `Dashboard.md` | `Dashboard.md`, `Logs/` |
| `/process-vault` | Write PlanFiles and route items to Done/ or Pending_Approval/ | `Needs_Action/*.md`, `Plans/*.md` | `Plans/`, `Done/`, `Pending_Approval/`, `Dashboard.md`, `Logs/` |

---

## Architecture

```
repo root/
├── src/
│   ├── watchers/
│   │   ├── base_watcher.py       # Abstract BaseWatcher (ABC)
│   │   └── filesystem_watcher.py # watchdog-based Inbox monitor
│   ├── skills/
│   │   ├── setup_vault.py        # /setup-vault skill logic
│   │   ├── triage_inbox.py       # /triage-inbox skill logic
│   │   └── process_vault.py      # /process-vault skill logic
│   └── utils/
│       ├── retry.py              # Exponential backoff decorator
│       └── logging.py            # NDJSONHandler + get_vault_logger
├── vault/                        # Obsidian vault (gitignored except .gitkeep)
│   ├── Dashboard.md              # Live status dashboard
│   ├── Company_Handbook.md       # Rules and HITL thresholds
│   ├── Inbox/                    # Drop files here to trigger watcher
│   ├── Needs_Action/             # Materialised ActionFiles
│   ├── Plans/                    # Claude-generated PlanFiles
│   ├── Pending_Approval/         # HITL approval requests
│   ├── Approved/                 # Human-approved items
│   ├── Rejected/                 # Human-rejected items
│   ├── Done/                     # Completed items
│   └── Logs/                     # NDJSON audit trail (YYYY-MM-DD.json)
├── .claude/commands/             # Agent Skill prompts
│   ├── setup-vault.md
│   ├── triage-inbox.md
│   └── process-vault.md
├── pm2.config.js                 # PM2 process config (DRY_RUN=true default)
├── pyproject.toml                # uv project (Python 3.13, watchdog, dotenv)
└── .env.example                  # Environment template (copy to .env)
```

**Key design decisions:**

- **Local-first**: All state is plain Markdown in your vault — no cloud, no database
- **Human-in-the-Loop (HITL)**: Sensitive items (invoice, payment, legal, etc.) are NEVER auto-processed — they go to `Pending_Approval/` and wait for you to physically move the file
- **DRY_RUN by default**: `DRY_RUN=true` is the default in both `.env.example` and `pm2.config.js` — you must explicitly opt in to live writes
- **Watchdog (OS-native events)**: The watcher uses `watchdog`'s Observer rather than polling, so file detection is near-instant
- **Idempotent skills**: Running `/setup-vault` or `/process-vault` twice is always safe

---

## Bronze Tier Scope

**Included:**
- Filesystem Watcher daemon (watchdog + PM2)
- Three Agent Skills (`/setup-vault`, `/triage-inbox`, `/process-vault`)
- HITL file-based approval workflow
- NDJSON audit log per day
- Obsidian vault as GUI

**Excluded (Silver+ tier):**
- Gmail / email watcher
- Ralph Wiggum self-correction loop
- MCP server integration
- Multi-agent orchestration
- Odoo / CRM integration
- Payments or external API calls

---

## Hackathon Submission Checklist

- [ ] SC-001: New file in Inbox triggers `Needs_Action/` entry within 2 minutes
- [ ] SC-002: `/process-vault` correctly handles 5 diverse test files
- [ ] SC-003: Watcher survives 5-minute kill/restart cycle via PM2
- [ ] SC-004: `Dashboard.md` reflects correct pending count after processing
- [ ] SC-005: No credentials found in vault `.md` files or git history
- [ ] SC-006: All three Agent Skills run without error and each leaves a log entry
- [ ] SC-007: `DRY_RUN=true` produces zero vault writes (confirmed by diff)

---

## Spec-Driven Development Artifacts

This project was built using the SDD-RI workflow. Artifacts are in `specs/001-bronze-digital-fte/`:

- [`spec.md`](specs/001-bronze-digital-fte/spec.md) — Feature requirements and user stories
- [`plan.md`](specs/001-bronze-digital-fte/plan.md) — Architecture and tech decisions
- [`tasks.md`](specs/001-bronze-digital-fte/tasks.md) — Dependency-ordered task list
- [`research.md`](specs/001-bronze-digital-fte/research.md) — Technical decisions and rationale
- [`data-model.md`](specs/001-bronze-digital-fte/data-model.md) — Entity schemas and state machine
- [`quickstart.md`](specs/001-bronze-digital-fte/quickstart.md) — Full setup guide

---

## Configuration Reference

`.env` file variables:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `VAULT_PATH` | Yes | — | Absolute path to your Obsidian vault |
| `DRY_RUN` | No | `true` | Set `false` for live vault writes |
| `WATCH_FOLDER` | No | `{VAULT_PATH}/Inbox` | Folder the watcher monitors |
| `LOG_LEVEL` | No | `INFO` | Python log level (DEBUG/INFO/WARNING/ERROR) |
