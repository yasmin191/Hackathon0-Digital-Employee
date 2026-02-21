# Research: Bronze Digital FTE — Personal AI Employee

**Branch**: `001-bronze-digital-fte` | **Date**: 2026-02-20
**Phase**: Phase 0 — Resolve all technical unknowns before design

---

## 1. Language & Runtime

**Decision**: Python 3.13 (as specified in hackathon prerequisites)
**Rationale**: Hackathon document mandates Python 3.13+. All Watcher examples in the blueprint
are Python. `uv` is the recommended package manager (hackathon pre-hackathon checklist: "Set up
a UV Python project").
**Alternatives considered**: None — mandated by hackathon.

---

## 2. Watcher Implementation Pattern

**Decision**: `watchdog` library for filesystem watching; `google-api-python-client` for Gmail
(optional). Base ABC pattern as shown in hackathon blueprint.
**Rationale**:
- The hackathon plan already defines `BaseWatcher(ABC)` with `check_for_updates()` and
  `create_action_file()`. Following this exactly avoids reinvention.
- `watchdog` uses OS-native filesystem events (inotify/FSEvents/ReadDirectoryChangesW) rather
  than polling, which is more efficient and lower latency.
- For Bronze, filesystem watcher is the default (no OAuth2 setup required).
**Alternatives considered**:
- Manual `os.listdir()` polling: simpler but misses events if check interval is too long.
- `watchfiles` (Rust-backed): faster but overkill for Bronze.

**Pattern**:
```python
class FileSystemWatcher(BaseWatcher):
    def check_for_updates(self) -> list:
        # Uses watchdog Observer + FileSystemEventHandler
        # Returns list of new files in the drop folder
    def create_action_file(self, item) -> Path:
        # Writes TYPE_<filename>.md to /Needs_Action/
```

---

## 3. Process Management (Windows)

**Decision**: PM2 (Node.js-based, cross-platform) for Bronze hackathon context.
**Rationale**:
- Hackathon document explicitly recommends PM2 as "the easiest developer-friendly tool" that
  "handles Python perfectly."
- Works on Windows without admin rights (unlike NSSM or Task Scheduler service installation).
- Simple commands: `pm2 start watcher.py --interpreter python3`, `pm2 save`, `pm2 startup`.
- Captures stdout/stderr to log files automatically.
**Alternatives considered**:
- NSSM (Non-Sucking Service Manager): requires admin, more complex setup.
- Windows Task Scheduler: no auto-restart on crash, only schedule-based.
- supervisord: Linux/macOS primary; works on Windows via WSL but adds friction.
- Custom watchdog.py loop: acceptable fallback if PM2 unavailable, but more code to maintain.

---

## 4. Dry-Run Pattern

**Decision**: Environment variable `DRY_RUN` + optional `--dry-run` CLI flag.
**Rationale**: Standard Python pattern; allows both programmatic and CLI invocation control.
**Implementation**:
```python
import os, argparse

def is_dry_run() -> bool:
    return os.getenv("DRY_RUN", "true").lower() == "true"

# In action methods:
if is_dry_run():
    logger.info(f"[DRY RUN] Would write {filepath}")
    return
# actual write
```
Default is `DRY_RUN=true` to prevent accidents during development.

---

## 5. JSON Structured Logging

**Decision**: Python standard `logging` module with a custom `JSONFormatter`; append to daily
file `Logs/YYYY-MM-DD.json` as newline-delimited JSON (NDJSON).
**Rationale**:
- No extra dependencies; `logging` is stdlib.
- NDJSON (one JSON object per line) is easy to parse, grep, and tail.
- Daily file rotation matches constitution requirement (`/Logs/YYYY-MM-DD.json`).
**Implementation**:
```python
import logging, json
from datetime import date
from pathlib import Path

class NDJSONHandler(logging.Handler):
    def __init__(self, log_dir: Path):
        super().__init__()
        self.log_dir = log_dir

    def emit(self, record):
        log_path = self.log_dir / f"{date.today().isoformat()}.json"
        entry = {
            "timestamp": self.formatter.formatTime(record),
            "action_type": getattr(record, "action_type", record.levelname),
            "actor": getattr(record, "actor", "system"),
            "target": getattr(record, "target", None),
            "parameters": getattr(record, "parameters", {}),
            "approval_status": getattr(record, "approval_status", "auto"),
            "approved_by": getattr(record, "approved_by", "system"),
            "result": record.getMessage(),
        }
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
```
**Alternatives considered**:
- `structlog`: powerful but adds a dependency for minimal gain at Bronze scale.
- Single `agent.log` file: doesn't match constitution's date-keyed requirement.

---

## 6. Exponential Backoff Retry

**Decision**: `functools.wraps` decorator as shown in hackathon blueprint, with stdlib only.
**Parameters**: max_attempts=3, base_delay=1s, max_delay=60s (per constitution VI).
**Implementation**:
```python
import time, logging
from functools import wraps

def with_retry(max_attempts=3, base_delay=1, max_delay=60):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except (ConnectionError, TimeoutError, OSError) as e:
                    if attempt == max_attempts - 1:
                        raise
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    logging.warning(f"Attempt {attempt+1} failed ({e}), retrying in {delay}s")
                    time.sleep(delay)
        return wrapper
    return decorator
```

---

## 7. Claude Agent Skills Format

**Decision**: Agent Skills live in `.claude/commands/<skill-name>.md`.
**Rationale**: This is the established Claude Code convention (all existing project commands
follow this pattern — e.g., `.claude/commands/sp.specify.md`, `sp.plan.md`, etc.).
**Format**: Each skill file is a Markdown prompt template invoked via `/skill-name`.
**Required structure** (per existing project patterns):
```markdown
# Skill: <name>
## User Input
$ARGUMENTS
## Outline
[prompt instructions for Claude]
```
**Bronze skills to create**:
- `triage-inbox` — reads `/Needs_Action/`, categorises items, updates Dashboard
- `process-vault` — orchestrates full read→reason→write cycle
- `setup-vault` — creates folder structure and template files on first run

---

## 8. Obsidian Vault — Action File Frontmatter

**Decision**: YAML frontmatter with standardised fields for all action files.
**Rationale**: Consistent frontmatter enables Claude to parse any action file with the same
logic regardless of source (filesystem, email, etc.).
**Standard frontmatter**:
```yaml
---
type: file_drop | email | general
source: <filename or sender>
received: <ISO 8601 timestamp>
priority: high | medium | low
status: pending | approved | done | rejected
hitl_required: true | false
---
```

---

## 9. Project Structure Decision

**Decision**: Single Python project at repo root using `uv`.
**Structure**:
```text
src/
├── watchers/
│   ├── base_watcher.py
│   └── filesystem_watcher.py
├── skills/           (Agent Skill implementations callable by Claude)
│   ├── triage_inbox.py
│   ├── process_vault.py
│   └── setup_vault.py
└── utils/
    ├── logging.py
    └── retry.py

.claude/commands/     (Agent Skills as Markdown prompt files)
├── triage-inbox.md
├── process-vault.md
└── setup-vault.md

vault/                (Obsidian vault — committed as template only)
├── Dashboard.md
├── Company_Handbook.md
├── Needs_Action/     (gitignored contents)
├── Done/             (gitignored contents)
├── Plans/            (gitignored contents)
├── Pending_Approval/ (gitignored contents)
├── Logs/             (gitignored contents)
└── Inbox/            (gitignored contents)

pyproject.toml        (uv project file)
.env.example          (.env template — committed; .env gitignored)
```

---

## 10. Dependency Resolution

**Resolved packages** (Bronze only):
| Package | Version | Purpose |
|---------|---------|---------|
| `watchdog` | ≥4.0 | Filesystem event monitoring |
| `python-dotenv` | ≥1.0 | Load `.env` file at startup |

**No additional dependencies needed** for Bronze filesystem watcher. Gmail watcher would
additionally require `google-api-python-client` and `google-auth-oauthlib`, deferred to Silver+.
