# Quickstart: Bronze Digital FTE — Personal AI Employee

**Branch**: `001-bronze-digital-fte` | **Date**: 2026-02-20

This guide gets the Bronze system running from scratch. Estimated time: 30–45 minutes.

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.13+ | https://python.org/downloads |
| uv | latest | `pip install uv` or https://docs.astral.sh/uv |
| Node.js | 24+ LTS | https://nodejs.org (for PM2) |
| PM2 | latest | `npm install -g pm2` |
| Obsidian | 1.10.6+ | https://obsidian.md/download |
| Claude Code | latest | `npm install -g @anthropic/claude-code` |

---

## Step 1: Clone and Set Up Python Project

```bash
# Clone the repository
git clone <repo-url>
cd <repo-dir>

# Create and activate uv environment
uv venv
# Windows (Cygwin/bash):
source .venv/Scripts/activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
uv pip install watchdog python-dotenv

# Verify
python --version   # should show 3.13.x
```

---

## Step 2: Configure Environment

```bash
# Copy the example env file
cp .env.example .env
```

Edit `.env` (NEVER commit this file):

```
# Absolute path to your Obsidian vault
VAULT_PATH=C:/Users/YourName/Documents/AI_Employee_Vault

# Keep true during development; set false only when ready for live operation
DRY_RUN=true

# Folder the filesystem watcher monitors for new files
WATCH_FOLDER=C:/Users/YourName/Documents/AI_Employee_Vault/Inbox

# Logging level: DEBUG | INFO | WARNING | ERROR
LOG_LEVEL=INFO
```

---

## Step 3: Set Up the Vault

Open Claude Code in the project directory and run:

```
/setup-vault
```

This creates all required folders and template files under your VAULT_PATH.

**Verify**: Open Obsidian, open your vault folder, confirm:
- `Dashboard.md` exists with the template content
- `Company_Handbook.md` exists with the default rules
- Folders exist: `Inbox/`, `Needs_Action/`, `Done/`, `Plans/`, `Pending_Approval/`, `Approved/`, `Rejected/`, `Logs/`

---

## Step 4: Test in Dry-Run Mode

With `DRY_RUN=true` (the default), start the Watcher:

```bash
python src/watchers/filesystem_watcher.py
```

Drop a test file into your `Inbox/` folder (e.g., create a text file named `test_task.txt`).

**Verify**: The terminal shows a log line like:
```
[DRY RUN] Would create: vault/Needs_Action/FILE_test_task_<timestamp>.md
```

No files are written. This confirms the Watcher detects events correctly.

---

## Step 5: Run the Watcher as a Daemon (PM2)

Once dry-run validates correctly, start the Watcher as a managed process:

```bash
pm2 start src/watchers/filesystem_watcher.py --interpreter python3 --name fte-watcher
pm2 save        # persist across reboots
pm2 startup     # configure OS startup (follow the printed command)
```

**Verify**:
```bash
pm2 status      # shows fte-watcher as "online"
pm2 logs fte-watcher  # shows detection log lines
```

---

## Step 6: Switch to Live Mode and Test

Edit `.env`: set `DRY_RUN=false`

```bash
pm2 restart fte-watcher
```

Drop a test file into `Inbox/`. **Verify** that within 30 seconds:
- A new `.md` action file appears in `vault/Needs_Action/`
- A JSON log line appears in `vault/Logs/YYYY-MM-DD.json`

Example action file created (`vault/Needs_Action/FILE_test_task_<timestamp>.md`):
```yaml
---
id: FILE_test_task_20260220-143022
type: file_drop
source: test_task.txt
received: 2026-02-20T14:30:22Z
priority: medium
status: pending
hitl_required: false
actor: watcher
---

## Summary
New file dropped for processing: test_task.txt

## Suggested Actions
- [ ] Review and categorise
- [ ] Create plan if action required
```

---

## Step 7: Run the AI Processing Cycle

Open Claude Code in the project directory and run:

```
/triage-inbox
```

This reads all items in `Needs_Action/` and updates `Dashboard.md` with categorised items.

Then run:

```
/process-vault
```

This reads, reasons about, and processes all pending items:
- Non-sensitive items → `Plans/` → `Done/`
- Sensitive items → `Pending_Approval/`

**Verify** in Obsidian:
- `Dashboard.md` shows updated Pending Items count and Recent Activity
- `Plans/` contains at least one `PLAN_*.md` file
- Processed items moved to `Done/`

---

## Step 8: Test HITL Approval Flow

Drop a file containing a sensitive keyword (e.g., create a file named `invoice_test.txt`
with content: "Invoice $500 for Client A"):

1. Watcher detects → `Needs_Action/FILE_invoice_test_*.md` (hitl_required: true)
2. Run `/process-vault` → `Pending_Approval/APPROVAL_invoice_test_*.md` created
3. Open the approval file in Obsidian
4. Move it to `Approved/` (or `Rejected/`)

**Verify**: The item stays in `Needs_Action/` until the approval file is moved.

---

## Troubleshooting

**Watcher not detecting files**
- Check `pm2 logs fte-watcher` for errors
- Verify `WATCH_FOLDER` in `.env` is an absolute path and the folder exists
- Try running the watcher directly: `python src/watchers/filesystem_watcher.py`

**Dashboard.md not updating**
- Run `/setup-vault` to ensure Dashboard.md exists
- Check `VAULT_PATH` is correct in `.env`
- Check `Logs/YYYY-MM-DD.json` for error entries

**PM2 not found**
- Run `npm install -g pm2`
- Ensure Node.js 24+ is installed: `node --version`

**DRY_RUN confusion**
- Check your `.env` file: `DRY_RUN=false` for live mode
- Restart PM2 after changing `.env`: `pm2 restart fte-watcher`

---

## Validation Checklist (Bronze Done When All Pass)

- [ ] SC-001: New file in Inbox triggers Needs_Action/ entry within 2 minutes
- [ ] SC-002: `/process-vault` correctly handles 5 diverse test files
- [ ] SC-003: Watcher survives 5-minute kill/restart cycle via PM2
- [ ] SC-004: Dashboard.md reflects correct pending count after processing
- [ ] SC-005: No credentials found in vault .md files or git history
- [ ] SC-006: All three Agent Skills (/setup-vault, /triage-inbox, /process-vault) run without error
- [ ] SC-007: DRY_RUN=true produces zero vault writes confirmed by diff
