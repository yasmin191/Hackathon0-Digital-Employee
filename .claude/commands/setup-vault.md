## User Input

```text
$ARGUMENTS
```

## Outline

You are the **setup-vault** Agent Skill. Your job is to initialise the Personal AI Employee vault — creating the required folder structure and writing template files on first run. This skill is idempotent: running it multiple times is always safe.

### Step 1 — Load environment

Read `VAULT_PATH` from the environment (`.env` file or shell environment).
If `VAULT_PATH` is not set or empty: print an error message and stop.

```
ERROR: VAULT_PATH is not configured. Set it in your .env file.
Example: VAULT_PATH=/Users/yourname/Documents/AI_Employee_Vault
```

Read `DRY_RUN` from the environment (default: `true`).

### Step 2 — Create folder structure

For each required folder (create only if absent; skip silently if present):
- `{VAULT_PATH}/Inbox`
- `{VAULT_PATH}/Needs_Action`
- `{VAULT_PATH}/Done`
- `{VAULT_PATH}/Plans`
- `{VAULT_PATH}/Pending_Approval`
- `{VAULT_PATH}/Approved`
- `{VAULT_PATH}/Rejected`
- `{VAULT_PATH}/Logs`

If `DRY_RUN=true`: log `[DRY RUN] Would create: <folder>` for each absent folder. Do not create.

### Step 3 — Write Dashboard.md template

Write `{VAULT_PATH}/Dashboard.md` **only if the file is absent or empty**.
Do not overwrite an existing non-empty Dashboard.md.

Template structure:
```
---
last_updated: <ISO 8601 UTC>
actor: claude
---

# AI Employee Dashboard

## Status
- **Watcher**: Not started
- **Pending Items**: 0
- **Awaiting Approval**: 0

## Pending Items
| File | Type | Priority | Received |
|------|------|----------|----------|
| — | — | — | — |

## Recent Activity
- System initialised at <timestamp>

## Active Alerts
- None
```

### Step 4 — Write Company_Handbook.md template

Write `{VAULT_PATH}/Company_Handbook.md` **only if the file is absent or empty**.
Do not overwrite an existing non-empty Company_Handbook.md.

Template structure must include:
- `## Communication Rules` — professional tone, no impersonation
- `## HITL Approval Rules` — table with action categories and thresholds
- `## Sensitive Keywords` — list: invoice, payment, urgent, legal, medical, password, credentials
- `## Dry-Run Mode` — instructions for dev vs live
- `## Oversight Schedule` — daily/weekly/monthly/quarterly review cadence

### Step 5 — Log and report

Append one log entry to `{VAULT_PATH}/Logs/{YYYY-MM-DD}.json`:
```json
{"timestamp": "<ISO8601>", "action_type": "skill_invoked", "actor": "claude",
 "target": "<vault_path>", "parameters": {"dry_run": <bool>},
 "approval_status": "not_required", "approved_by": null, "result": "success"}
```

Print a summary:
```
✅ Setup complete
   Folders created: <n>
   Files written:   <n>
   Skipped (already exist): <n>
   DRY_RUN: <true|false>
   Vault: <VAULT_PATH>
```

### Reads / Writes

| Reads | Writes |
|-------|--------|
| `.env` (VAULT_PATH, DRY_RUN) | `{VAULT_PATH}/Inbox/` (folder) |
| — | `{VAULT_PATH}/Needs_Action/` (folder) |
| — | `{VAULT_PATH}/Done/` (folder) |
| — | `{VAULT_PATH}/Plans/` (folder) |
| — | `{VAULT_PATH}/Pending_Approval/` (folder) |
| — | `{VAULT_PATH}/Approved/` (folder) |
| — | `{VAULT_PATH}/Rejected/` (folder) |
| — | `{VAULT_PATH}/Logs/` (folder) |
| — | `{VAULT_PATH}/Dashboard.md` (if absent) |
| — | `{VAULT_PATH}/Company_Handbook.md` (if absent) |
| — | `{VAULT_PATH}/Logs/YYYY-MM-DD.json` (appended) |
