---
description: "Task list for Bronze Digital FTE — Personal AI Employee"
---

# Tasks: Bronze Digital FTE — Personal AI Employee

**Input**: Design documents from `specs/001-bronze-digital-fte/`
**Prerequisites**: plan.md ✅ spec.md ✅ research.md ✅ data-model.md ✅ contracts/ ✅

**Organization**: Tasks grouped by user story to enable independent implementation and testing.
**Tests**: Not explicitly requested in spec — no test tasks generated.

---

## Phase 1: Setup (Project Initialization)

**Purpose**: Bootstrap the Python project and shared scaffolding before any story work begins.

- [x] T001 Initialize uv Python 3.13 project: run `uv init` at repo root, configure `pyproject.toml` with `name="bronze-digital-fte"`, `python=">=3.13"`, dependencies `watchdog>=4.0`, `python-dotenv>=1.0`
- [x] T002 [P] Create source package skeleton: create `src/__init__.py`, `src/watchers/__init__.py`, `src/skills/__init__.py`, `src/utils/__init__.py`
- [x] T003 [P] Create `.gitignore` at repo root covering `.env`, `__pycache__/`, `.pytest_cache/`, `.venv/`, `vault/Needs_Action/*`, `vault/Done/*`, `vault/Plans/*`, `vault/Pending_Approval/*`, `vault/Approved/*`, `vault/Rejected/*`, `vault/Logs/*`, `vault/Inbox/*`
- [x] T004 [P] Create `.env.example` at repo root with fields: `VAULT_PATH=`, `DRY_RUN=true`, `WATCH_FOLDER=`, `LOG_LEVEL=INFO`
- [x] T005 [P] Create `vault/` directory tree at repo root: `vault/Dashboard.md` (empty), `vault/Company_Handbook.md` (empty), and empty folders `Inbox/`, `Needs_Action/`, `Done/`, `Plans/`, `Pending_Approval/`, `Approved/`, `Rejected/`, `Logs/` — add `.gitkeep` to each empty folder

**Checkpoint**: `uv run python --version` returns 3.13.x; `pyproject.toml` and `.env.example` exist at repo root; vault directory tree visible.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared utilities that ALL user stories depend on. MUST be complete before any story begins.

- [x] T006 Implement `src/utils/retry.py`: `with_retry(max_attempts=3, base_delay=1, max_delay=60)` decorator using `functools.wraps`; catches `ConnectionError`, `TimeoutError`, `OSError`; logs warning with attempt count and delay before each retry; re-raises on final attempt
- [x] T007 [P] Implement `src/utils/logging.py`: `NDJSONHandler(log_dir: Path)` class extending `logging.Handler`; `emit()` appends one JSON line per call to `{log_dir}/{date.today().isoformat()}.json`; JSON fields: `timestamp`, `action_type`, `actor`, `target`, `parameters`, `approval_status`, `approved_by`, `result`; file created if absent; lines appended never overwritten
- [x] T008 [P] Implement `src/utils/logging.py` helper: `get_vault_logger(log_dir: Path) -> logging.Logger` factory that attaches `NDJSONHandler` and a `StreamHandler` for console output; returns configured logger
- [x] T009 Implement `src/watchers/base_watcher.py`: abstract `BaseWatcher(ABC)` with `__init__(vault_path: str, check_interval: int = 60)`; properties `self.vault_path: Path`, `self.needs_action: Path`, `self.processed_ids: set`; abstract methods `check_for_updates() -> list` and `create_action_file(item) -> Path`; `is_dry_run() -> bool` from `os.getenv("DRY_RUN", "true")`; `run()` loop with try/except and `time.sleep(self.check_interval)`

**Checkpoint**: `uv run python -c "from src.utils.retry import with_retry; from src.utils.logging import NDJSONHandler; from src.watchers.base_watcher import BaseWatcher; print('OK')"` prints OK without error.

---

## Phase 3: User Story 1 — Vault Setup & Dashboard View (Priority: P1) 🎯 MVP

**Goal**: Vault folder structure, `Dashboard.md`, and `Company_Handbook.md` exist and are correctly populated. Verifiable in Obsidian with no code running.

**Independent Test**: Run `/setup-vault` skill. Open Obsidian vault. Confirm `Dashboard.md` has sections: Status, Pending Items, Recent Activity, Active Alerts. Confirm `Company_Handbook.md` has at least one HITL rule. Confirm all 9 folders exist.

### Implementation for User Story 1

- [x] T010 [US1] Implement `src/skills/setup_vault.py`: `SetupVaultSkill` class with `run(vault_path: Path, dry_run: bool) -> dict`; creates folders `Inbox`, `Needs_Action`, `Done`, `Plans`, `Pending_Approval`, `Approved`, `Rejected`, `Logs` if absent; skips silently if already present; appends `LogEntry` with `action_type="setup_vault"` to `Logs/YYYY-MM-DD.json`
- [x] T011 [US1] Add `write_dashboard_template(vault_path: Path, dry_run: bool)` to `src/skills/setup_vault.py`: writes `vault/Dashboard.md` only if absent; template must include YAML frontmatter (`last_updated`, `actor`), and sections `## Status`, `## Pending Items` (table with columns File, Type, Priority, Received), `## Recent Activity`, `## Active Alerts`
- [x] T012 [US1] Add `write_handbook_template(vault_path: Path, dry_run: bool)` to `src/skills/setup_vault.py`: writes `vault/Company_Handbook.md` only if absent; template must include sections `## Communication Rules`, `## HITL Approval Rules` (table), `## Sensitive Keywords`, `## Dry-Run Mode`; the sensitive keywords list MUST contain: invoice, payment, urgent, legal, medical, password, credentials
- [x] T013 [US1] Create `.claude/commands/setup-vault.md` Agent Skill prompt: include `## User Input` section, `## Outline` with numbered steps matching `src/skills/setup_vault.py` behaviour (read VAULT_PATH from env, create folders, write templates if absent, log result); reference vault paths read/written

**Checkpoint (US1 done)**: Run `/setup-vault` in Claude Code. Open Obsidian at VAULT_PATH. Confirm Dashboard.md renders with all 4 sections, Company_Handbook.md has HITL table, all 9 subfolders exist. SC-006 partial: setup-vault skill executes without error.

---

## Phase 4: User Story 2 — Automatic Event Detection via Watcher (Priority: P2)

**Goal**: Filesystem Watcher daemon detects files dropped in `vault/Inbox/` and writes ActionFile `.md` to `vault/Needs_Action/` within 30 seconds. Dry-run mode logs only.

**Independent Test**: Start watcher with `DRY_RUN=false`. Drop `test_task.txt` into `vault/Inbox/`. Within 30 seconds verify `vault/Needs_Action/FILE_test_task_<timestamp>.md` exists with correct frontmatter. Then restart with `DRY_RUN=true`, drop another file, verify NO new file in `Needs_Action/` but console shows `[DRY RUN]` log.

### Implementation for User Story 2

- [x] T014 [US2] Implement `src/watchers/filesystem_watcher.py`: `FileSystemWatcher(BaseWatcher)` using `watchdog` `Observer` + `FileSystemEventHandler`; `check_for_updates()` returns list of new file paths detected in `self.watch_folder` since last check (use `processed_ids` set to deduplicate); `watch_folder` set from `os.getenv("WATCH_FOLDER")` falling back to `vault/Inbox/`
- [x] T015 [US2] Implement `create_action_file(item: Path) -> Path` in `src/watchers/filesystem_watcher.py`: generates `id = f"FILE_{item.stem}_{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"`, writes YAML frontmatter (id, type=file_drop, source=item.name, received=ISO8601 UTC, priority=medium, status=pending, hitl_required=false, actor=watcher) plus `## Summary` and `## Suggested Actions` body to `vault/Needs_Action/{id}.md`; if `is_dry_run()` logs `[DRY RUN] Would create {filepath}` and returns without writing; appends LogEntry with `action_type="action_created"`
- [x] T016 [US2] Add sensitive keyword detection to `create_action_file()` in `src/watchers/filesystem_watcher.py`: reads item filename and any text content; if any keyword from `SENSITIVE_KEYWORDS = ["invoice","payment","urgent","legal","medical","password","credentials"]` found (case-insensitive), sets `hitl_required=true` and `priority=high` in the ActionFile frontmatter
- [x] T017 [US2] Add `run()` override and PM2 entry point to `src/watchers/filesystem_watcher.py`: `if __name__ == "__main__"` block loads `.env` via `python-dotenv`, validates `VAULT_PATH` env var (exit 1 if missing), instantiates `FileSystemWatcher`, calls `watcher.run()`; `run()` uses `watchdog Observer` started with `schedule(handler, watch_folder, recursive=False)` — NOT polling loop
- [x] T018 [US2] Create `pm2.config.js` at repo root: single app entry `name: "fte-watcher"`, `script: "src/watchers/filesystem_watcher.py"`, `interpreter: "python3"`, `restart_delay: 3000`, `max_restarts: 10`, `env: { DRY_RUN: "true" }`

**Checkpoint (US2 done)**: `pm2 start pm2.config.js` shows `fte-watcher` as online. Drop a file → ActionFile appears in `Needs_Action/` within 30s. Drop file with "invoice" in name → `hitl_required: true` in frontmatter. SC-001 verified. SC-003: kill watcher with `pm2 stop fte-watcher`, wait 30s, `pm2 start` — verify auto-restart. SC-007: `DRY_RUN=true` → no files written.

---

## Phase 5: User Story 3 — Claude Reads and Acts on Vault Tasks (Priority: P3)

**Goal**: Claude reads all ActionFiles from `Needs_Action/`, writes PlanFiles to `Plans/`, moves items to `Done/` (non-sensitive) or `Pending_Approval/` (HITL), updates `Dashboard.md` and `Logs/`.

**Independent Test**: Place 5 sample ActionFiles in `Needs_Action/` (2 normal, 2 sensitive/payment, 1 duplicate-already-planned). Run `/process-vault`. Verify: 2 normal → `Plans/` + `Done/`; 2 sensitive → `Pending_Approval/`; 1 duplicate → skipped with log. Dashboard.md reflects correct counts. SC-002 verified.

### Implementation for User Story 3

- [x] T019 [US3] Implement `src/skills/triage_inbox.py`: `TriageInboxSkill` with `run(vault_path: Path, dry_run: bool) -> dict`; reads all `.md` files in `vault/Needs_Action/`; parses YAML frontmatter using `re` or `yaml` stdlib; applies categorisation rules from `contracts/triage-inbox.md` (keyword scan sets `hitl_required=true` and `priority=high`); returns dict of `{filename: {type, priority, hitl_required}}`; handles missing/malformed frontmatter gracefully (uses defaults, logs warning); appends LogEntry per file processed
- [x] T020 [US3] Add `update_dashboard(vault_path: Path, items: list, dry_run: bool)` to `src/skills/triage_inbox.py`: rewrites `## Pending Items` table in `Dashboard.md` with triaged items; updates `last_updated` frontmatter field; if `Needs_Action/` is empty writes "No pending items" row; if `dry_run=True` logs intended update without writing
- [x] T021 [US3] Implement `src/skills/process_vault.py`: `ProcessVaultSkill` with `run(vault_path: Path, dry_run: bool) -> dict`; calls `TriageInboxSkill.run()` first; processes files in order: high priority first, then medium, then low, FIFO within same priority; skips files where matching `source_action` already exists in `Plans/` (idempotency check); appends LogEntry with `action_type="process_vault_complete"` at end
- [x] T022 [US3] Add `write_plan_file(vault_path: Path, action_file: Path, frontmatter: dict, dry_run: bool) -> Path` to `src/skills/process_vault.py`: generates PlanFile at `vault/Plans/PLAN_{slug}_{timestamp}.md` with YAML frontmatter (id, type=plan, source_action=action_id, status=pending, created, actor=claude) and body sections `## Objective`, `## Reasoning`, `## Steps`, `## Outcome`; appends LogEntry with `action_type="plan_created"`
- [x] T023 [US3] Add `route_action_file(vault_path: Path, action_file: Path, frontmatter: dict, dry_run: bool)` to `src/skills/process_vault.py`: if `hitl_required=false` → move ActionFile to `vault/Done/` and log `action_type="item_done"`; if `hitl_required=true` → write ApprovalRequest to `vault/Pending_Approval/APPROVAL_{slug}_{timestamp}.md` with YAML frontmatter (id, type=approval_request, action_type, source_plan, status=pending, created, expires=created+24h, actor=claude) and body sections `## What Requires Approval`, `## Details`, `## To Approve`, `## To Reject`; log `action_type="approval_requested"`
- [x] T024 [US3] Add final `update_dashboard_post_processing(vault_path: Path, dry_run: bool)` call in `src/skills/process_vault.py`: recounts files in `Needs_Action/` and `Pending_Approval/`, prepends new entry to `## Recent Activity` list in `Dashboard.md`, updates `last_updated` timestamp; trims Recent Activity to last 10 entries
- [x] T025 [US3] Create `.claude/commands/process-vault.md` Agent Skill prompt: `## Outline` with steps: load env, call `ProcessVaultSkill.run()`, print summary of items processed/routed/skipped, handle empty vault gracefully; reference all vault paths read/written; include HITL gate enforcement note from `contracts/process-vault.md`

**Checkpoint (US3 done)**: Run `/process-vault` with 5 test ActionFiles. Verify state transitions match data-model.md state machine. SC-002 verified (100% processed correctly). SC-004: Dashboard.md updated within 60s of run.

---

## Phase 6: User Story 4 — AI Functionality Packaged as Agent Skills (Priority: P4)

**Goal**: All three Agent Skills (`/setup-vault`, `/triage-inbox`, `/process-vault`) are complete, invokable, and each appends a log entry to `Logs/YYYY-MM-DD.json` on completion.

**Independent Test**: In a clean vault (only `.env` set), invoke each skill in order: `/setup-vault` → vault created; `/triage-inbox` on empty vault → "No pending items" in Dashboard.md; drop 2 files and run `/process-vault` → plans created. Each invocation produces a log entry. SC-006 verified.

### Implementation for User Story 4

- [x] T026 [P] [US4] Create `.claude/commands/triage-inbox.md` Agent Skill prompt: `## Outline` with steps matching `src/skills/triage_inbox.py` behaviour; include categorisation rules table from `contracts/triage-inbox.md`; reference vault paths; include empty-vault handling note
- [x] T027 [US4] Verify each skill's log entry: ensure `src/skills/setup_vault.py`, `src/skills/triage_inbox.py`, and `src/skills/process_vault.py` each append at least one `LogEntry` with `action_type="skill_invoked"` (or skill-specific type) containing `timestamp`, `actor="claude"`, `result="success"|"failure"` — review all three files and add missing log calls
- [x] T028 [US4] Write `README.md` at repo root: sections: Project Overview, Prerequisites table (Python 3.13, uv, Node.js, PM2, Obsidian, Claude Code), Quick Start (5 steps referencing quickstart.md), Agent Skills reference table (command, purpose, reads, writes), Architecture diagram (ASCII from plan.md), Bronze Tier scope statement, Hackathon submission checklist

**Checkpoint (US4 done)**: All three skills invokable without error. Each leaves a log entry. README.md complete. SC-006 fully verified.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Security hardening, validation, and Bronze acceptance criteria sign-off.

- [x] T029 [P] Security audit: grep repo for hardcoded secrets, tokens, or credentials; verify `.gitignore` covers `.env`, `vault/Logs/*`, `vault/Needs_Action/*`, `vault/Done/*`, `vault/Plans/*`, `vault/Pending_Approval/*`; confirm `vault/Dashboard.md` and `vault/Company_Handbook.md` contain no real personal data in committed state. SC-005 verified.
- [x] T030 [P] Validate `.env.example`: confirm all 4 fields present (`VAULT_PATH`, `DRY_RUN`, `WATCH_FOLDER`, `LOG_LEVEL`); confirm `DRY_RUN=true` is the default value; confirm file is committed and `.env` is gitignored
- [x] T031 Run Bronze validation checklist from `specs/001-bronze-digital-fte/quickstart.md` end-to-end: tick off SC-001 through SC-007 in sequence; document any failures as follow-up issues

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately; all T001–T005 can run in parallel after T001
- **Foundational (Phase 2)**: Depends on Setup completion — T006/T007/T008 can run in parallel; T009 depends on T006 (retry used in BaseWatcher)
- **US1 (Phase 3)**: Depends on Foundational — T010→T011→T012 sequential; T013 [P] with T010
- **US2 (Phase 4)**: Depends on Foundational — T014→T015→T016 sequential; T017/T018 [P] after T015
- **US3 (Phase 5)**: Depends on US1 (Dashboard.md must exist) and Foundational — T019→T020→T021→T022→T023→T024 sequential; T025 [P] after T021
- **US4 (Phase 6)**: Depends on US1, US2, US3 all complete — T026 [P] with T027; T028 last
- **Polish (Phase 7)**: Depends on all story phases complete — T029/T030 [P] with each other

### User Story Dependencies

- **US1 (P1)**: Depends on Foundational only — delivers standalone vault MVP
- **US2 (P2)**: Depends on Foundational only — independently testable (just drop a file)
- **US3 (P3)**: Depends on US1 (Dashboard.md schema must exist) — independently testable
- **US4 (P4)**: Depends on US1+US2+US3 complete (skills wrap all prior work)

### Within Each Phase

- Models/utilities before services that use them
- Core implementation before Agent Skill `.md` files
- Story complete and checkpoint verified before moving to next phase

### Parallel Opportunities

- **Phase 1**: T002, T003, T004, T005 all parallel after T001
- **Phase 2**: T006, T007/T008 in parallel; T009 after T006
- **Phase 3**: T013 parallel with T010 start
- **Phase 4**: T017, T018 parallel after T015
- **Phase 5**: T025 parallel after T021
- **Phase 6**: T026, T027 parallel; T028 last
- **Phase 7**: T029, T030 parallel

---

## Parallel Execution Examples

### Phase 1 (after T001 completes)
```bash
# Launch in parallel:
Task: "T002 Create src package skeleton"
Task: "T003 Create .gitignore"
Task: "T004 Create .env.example"
Task: "T005 Create vault directory tree"
```

### Phase 2 (after Phase 1 completes)
```bash
# Launch in parallel:
Task: "T006 Implement retry.py"
Task: "T007+T008 Implement logging.py"
# Then after T006:
Task: "T009 Implement base_watcher.py"
```

### Phase 4 (after T015 completes)
```bash
# Launch in parallel:
Task: "T016 Add keyword detection"
Task: "T017 Add run() entry point"
Task: "T018 Create pm2.config.js"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only) — Est. 1–2 hours

1. Complete Phase 1: Setup (T001–T005)
2. Complete Phase 2: Foundational (T006–T009)
3. Complete Phase 3: US1 (T010–T013)
4. **STOP AND VALIDATE**: Open Obsidian → `Dashboard.md` renders → vault structure confirmed
5. Demo: vault is browsable, rules are readable — Bronze foundation visible

### Incremental Delivery — Full Bronze

1. Foundation (US1) → validate in Obsidian
2. Watcher (US2) → validate: drop file → ActionFile appears → PM2 survives restart
3. Claude Processing (US3) → validate: run `/process-vault` → files routed correctly
4. Agent Skills (US4) → validate: all 3 skills invokable + logged
5. Polish (Phase 7) → sign off Bronze checklist SC-001 through SC-007

---

## Notes

- `[P]` = parallelizable (different files, no blocking dependencies)
- `[USn]` = maps to User Story n from spec.md
- All file paths are relative to repo root
- `vault/` contents (except Dashboard.md and Company_Handbook.md templates) are gitignored
- Tests are NOT included per spec — add `pytest` tasks only if TDD approach is requested
- Verify Bronze validation checklist in `specs/001-bronze-digital-fte/quickstart.md` after Phase 7
