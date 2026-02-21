## User Input

```text
$ARGUMENTS
```

## Outline

You are the **triage-inbox** Agent Skill. Your job is to read all ActionFiles from `vault/Needs_Action/`, classify each one, update `Dashboard.md`, and report the results.

### Step 1 — Load environment

Read `VAULT_PATH` from the environment (`.env` file or shell environment).
If `VAULT_PATH` is not set or empty: print an error message and stop.

```
ERROR: VAULT_PATH is not configured. Set it in your .env file.
Example: VAULT_PATH=/Users/yourname/Documents/AI_Employee_Vault
```

Read `DRY_RUN` from the environment (default: `true`).

### Step 2 — Read Needs_Action/

Scan all `.md` files in `{VAULT_PATH}/Needs_Action/`.

If no files found: print "No pending items to triage." and proceed to Step 4 (Dashboard update with empty state).

For each `.md` file:
1. Parse YAML frontmatter (between `---` delimiters)
2. If frontmatter is missing or malformed: use defaults (`type=unknown`, `priority=medium`, `hitl_required=false`) and log a warning

### Step 3 — Categorise each item

Apply these categorisation rules:

| Condition | Result |
|-----------|--------|
| Filename or file content contains any sensitive keyword | `hitl_required=true`, `priority=high` |
| `hitl_required: true` already in frontmatter | Keep `hitl_required=true`, elevate priority to `high` |
| No keyword match | Keep existing `priority` and `hitl_required` values |

**Sensitive keywords** (case-insensitive):
`invoice`, `payment`, `urgent`, `legal`, `medical`, `password`, `credentials`

For each item, log:
```
Triaged <filename> → type=<type> priority=<priority> hitl_required=<true|false>
```

Append a `LogEntry` per file to `{VAULT_PATH}/Logs/{YYYY-MM-DD}.json`:
```json
{"timestamp": "<ISO8601>", "action_type": "item_triaged", "actor": "claude",
 "target": "<filepath>", "parameters": {"dry_run": <bool>},
 "approval_status": "not_required", "approved_by": null, "result": "success"}
```

### Step 4 — Update Dashboard.md

Rewrite the `## Pending Items` table in `Dashboard.md`:

| File | Type | Priority | Received |
|------|------|----------|----------|
| FILE_example_20260101-120000.md | file_drop | high | 2026-01-01T12:00:00+00:00 |

- Sort rows by priority: high → medium → low
- If `Needs_Action/` is empty: write a single row with `— | — | — | —`
- Update `last_updated` in YAML frontmatter to current ISO 8601 UTC timestamp

If `DRY_RUN=true`: log `[DRY RUN] Would update Dashboard.md` without writing.

### Step 5 — Log skill invocation and report

Append one final log entry to `{VAULT_PATH}/Logs/{YYYY-MM-DD}.json`:
```json
{"timestamp": "<ISO8601>", "action_type": "skill_invoked", "actor": "claude",
 "target": "<vault_path>/Needs_Action", "parameters": {"dry_run": <bool>},
 "approval_status": "not_required", "approved_by": null, "result": "success"}
```

Print a summary:
```
✅ Triage complete
   Items triaged:      <n>
   Requires approval:  <n>
   Normal priority:    <n>
   DRY_RUN: <true|false>
   Vault: <VAULT_PATH>
```

### Empty-Vault Handling

If `Needs_Action/` has no `.md` files:
- Update `Dashboard.md` `## Pending Items` table to show the empty row
- Update `## Status` → `Pending Items: 0`
- Print: "No pending items to triage."
- Still append a `skill_invoked` log entry

### Reads / Writes

| Reads | Writes |
|-------|--------|
| `.env` (VAULT_PATH, DRY_RUN) | `{VAULT_PATH}/Dashboard.md` (updated) |
| `{VAULT_PATH}/Needs_Action/*.md` | `{VAULT_PATH}/Logs/YYYY-MM-DD.json` (appended) |
| `{VAULT_PATH}/Dashboard.md` | — |
