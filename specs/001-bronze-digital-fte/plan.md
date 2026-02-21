# Implementation Plan: Bronze Digital FTE — Personal AI Employee

**Branch**: `001-bronze-digital-fte` | **Date**: 2026-02-20 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-bronze-digital-fte/spec.md`

---

## Summary

Build the Bronze-tier foundation of a Personal AI Employee: an Obsidian vault with a structured
folder system, one filesystem-based Python Watcher daemon that detects dropped files and writes
action files, and Claude Code Agent Skills that read-reason-write back to the vault. All
sensitive actions are gated behind a HITL approval file workflow. No external actions (email,
payments, MCP) are in scope — output is vault-only.

---

## Technical Context

**Language/Version**: Python 3.13 (uv project)
**Primary Dependencies**: watchdog >=4.0, python-dotenv >=1.0
**Storage**: Local filesystem (Obsidian Markdown vault) — no database
**Testing**: pytest
**Target Platform**: Windows 10/11 (Cygwin/bash compatible); cross-platform Python
**Project Type**: single
**Performance Goals**: Watcher detects new files within 30s; Claude processes Needs_Action/ within 2 minutes of invocation
**Constraints**: No external API calls in Bronze; vault local storage only; DRY_RUN=true must be the default
**Scale/Scope**: Single user, single machine, fewer than 50 action files per day

---

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Status |
|-----------|-------|--------|
| I. Local-First | Vault on local filesystem; no cloud sync; .env gitignored | PASS |
| II. HITL | hitl_required flag on ActionFiles; ApprovalRequest blocks gated actions | PASS |
| III. Watchers | FileSystemWatcher as daemon via PM2; Ralph Wiggum deferred to Silver+ | PASS |
| IV. Agent Skills | All Claude actions packaged as .claude/commands/*.md skills | PASS |
| V. Audit Logging | NDJSON Logs/YYYY-MM-DD.json written by every component | PASS |
| VI. Graceful Degradation | with_retry decorator; PM2 auto-restart; DRY_RUN default | PASS |
| VII. YAGNI | No MCP, no email, no Ralph Wiggum, no Odoo — strictly Bronze | PASS |
| Security | .env gitignored; no secrets in vault; DRY_RUN=true default | PASS |

**Constitution Check: ALL GATES PASS — proceed to implementation.**

---

## Project Structure

### Documentation (this feature)

```text
specs/001-bronze-digital-fte/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── setup-vault.md
│   ├── triage-inbox.md
│   └── process-vault.md
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
src/
├── watchers/
│   ├── __init__.py
│   ├── base_watcher.py
│   └── filesystem_watcher.py
├── skills/
│   ├── __init__.py
│   ├── setup_vault.py
│   ├── triage_inbox.py
│   └── process_vault.py
└── utils/
    ├── __init__.py
    ├── logging.py
    └── retry.py

.claude/commands/
├── setup-vault.md
├── triage-inbox.md
└── process-vault.md

vault/
├── Dashboard.md
├── Company_Handbook.md
├── Needs_Action/
├── Done/
├── Plans/
├── Pending_Approval/
├── Approved/
├── Rejected/
├── Inbox/
└── Logs/

tests/
├── unit/
│   ├── test_base_watcher.py
│   ├── test_filesystem_watcher.py
│   ├── test_logging.py
│   └── test_retry.py
└── integration/
    └── test_watcher_to_vault.py

pyproject.toml
.env.example
.env                     (gitignored)
.gitignore
README.md
```

**Structure Decision**: Single Python project at repo root using uv. No web framework, no
database, no frontend. All AI logic lives in Agent Skills under `.claude/commands/`.

---

## Architecture: Component Interactions

```
[Drop folder or vault/Inbox/]
        |
        v
FileSystemWatcher (PM2 daemon)
        |  on_created event
        v
create_action_file() --> vault/Needs_Action/FILE_*.md
        |                         |
        |                   LogEntry --> Logs/YYYY-MM-DD.json
        |
[User invokes /process-vault manually or via cron]
        |
        v
/process-vault skill (Claude Code)
        |
        |-- reads all files in Needs_Action/
        |
        |-- for each file:
        |     |-- hitl_required=false --> Plans/PLAN_*.md --> Done/
        |     `-- hitl_required=true  --> Pending_Approval/APPROVAL_*.md
        |
        `-- update Dashboard.md + append to Logs/
```

---

## Key Design Decisions

### Decision 1: Filesystem Watcher as default (not Gmail)
**Choice**: watchdog-based filesystem watcher monitoring vault/Inbox/.
**Rationale**: No OAuth2, works offline, simple to test by dropping a file.
**Impact**: User drops files into vault/Inbox/; Gmail Watcher deferred to Silver+.

### Decision 2: Manual Claude invocation (no Ralph Wiggum loop)
**Choice**: User runs /process-vault manually or via cron.
**Rationale**: Ralph Wiggum is Silver+. Bronze requires only demonstrable manual trigger.
**Impact**: Agent does not run autonomously; user invokes per processing run.

### Decision 3: No MCP servers
**Choice**: All output is vault files only; no email, no payment, no social media.
**Rationale**: Bronze spec explicitly excludes external actions.

### Decision 4: uv for Python project management
**Choice**: uv as package manager.
**Rationale**: Hackathon prerequisites mandate "Set up a UV Python project."

---

## Non-Functional Requirements

| NFR | Target | How Achieved |
|-----|--------|--------------|
| Privacy | No data leaves machine | No network calls in Bronze |
| Security | No secrets in code or vault | .env gitignored; env vars only |
| Reliability | Watcher auto-restarts on crash | PM2 save + restart policy |
| Debuggability | Full audit trail | NDJSON log every action |
| Dry-run safety | Default non-destructive | DRY_RUN=true in .env.example |

---

## Complexity Tracking

> No constitution violations — no entries required.
