## User Input

```text
$ARGUMENTS
```

## Outline

You are the **process-vault** Agent Skill. Your job is to read all ActionFiles from `vault/Needs_Action/`, write PlanFiles, route items to `vault/Done/` or `vault/Pending_Approval/`, and update `Dashboard.md`.

### Step 1 — Load environment

Read `VAULT_PATH` from the environment (`.env` file or shell environment).
If `VAULT_PATH` is not set or empty: print an error message and stop.

```
ERROR: VAULT_PATH is not configured. Set it in your .env file.
Example: VAULT_PATH=/Users/yourname/Documents/AI_Employee_Vault
```

Read `DRY_RUN` from the environment (default: `true`).

### Step 2 — Triage Needs_Action/

Call `TriageInboxSkill.run(vault_path, dry_run)` to classify all `.md` files in `vault/Needs_Action/`.

Categorisation rules (from `contracts/triage-inbox.md`):
- If filename or content contains any sensitive keyword → `hitl_required=true`, `priority=high`
- Sensitive keywords: `invoice`, `payment`, `urgent`, `legal`, `medical`, `password`, `credentials`
- All other items default to `priority=medium`, `hitl_required=false`

If `Needs_Action/` is empty → print "No pending items to process." and stop.

### Step 3 — Process items in priority order

Process files in order: **high** → **medium** → **low**, FIFO within the same priority tier.

For each ActionFile:

1. **Idempotency check**: if a matching PlanFile already exists in `Plans/` (contains `source_action: <id>`), skip and log.
2. **Write PlanFile** to `vault/Plans/PLAN_{slug}_{timestamp}.md` with YAML frontmatter:
   ```
   id, type=plan, source_action, status=pending, created, actor=claude
   ```
   and body sections: `## Objective`, `## Reasoning`, `## Steps`, `## Outcome`.
3. **Route**:
   - `hitl_required=false` → move ActionFile to `vault/Done/`, log `action_type="item_done"`
   - `hitl_required=true` → write `vault/Pending_Approval/APPROVAL_{slug}_{timestamp}.md` with YAML frontmatter (id, type=approval_request, source_action, source_plan, status=pending, created, expires=+24h, actor=claude) and body sections: `## What Requires Approval`, `## Details`, `## To Approve`, `## To Reject`; log `action_type="approval_requested"`

If `DRY_RUN=true`: log `[DRY RUN] Would create/move: <path>` for each operation. Do not write or move.

### Step 4 — Update Dashboard.md

After processing all items:
- Update `last_updated` frontmatter field to current ISO 8601 UTC timestamp
- Update `## Status` section: recount `Needs_Action/` and `Pending_Approval/` files
- Prepend new entry to `## Recent Activity` list (keep last 10 entries)

### Step 5 — Log and report

Append one final log entry to `{VAULT_PATH}/Logs/{YYYY-MM-DD}.json`:
```json
{"timestamp": "<ISO8601>", "action_type": "process_vault_complete", "actor": "claude",
 "target": "<vault_path>/Needs_Action", "parameters": {"dry_run": <bool>},
 "approval_status": "not_required", "approved_by": null, "result": "success"}
```

Print a summary:
```
✅ Process complete
   Items processed:  <n>
   Routed to Done:   <n>
   Awaiting Approval: <n>
   Skipped (already planned): <n>
   DRY_RUN: <true|false>
   Vault: <VAULT_PATH>
```

### HITL Gate Enforcement

**CRITICAL**: Items with `hitl_required: true` MUST NEVER be moved to `Done/` automatically.
They MUST be written to `Pending_Approval/` and require a human to physically move the
approval file to `Approved/` or `Rejected/` before any further automated action is taken.

This is a non-negotiable safety rule (Constitution Principle II — Human-in-the-Loop).

### Reads / Writes

| Reads | Writes |
|-------|--------|
| `.env` (VAULT_PATH, DRY_RUN) | `{VAULT_PATH}/Plans/PLAN_*.md` (new) |
| `{VAULT_PATH}/Needs_Action/*.md` | `{VAULT_PATH}/Done/*.md` (moved from Needs_Action) |
| `{VAULT_PATH}/Plans/*.md` (idempotency) | `{VAULT_PATH}/Pending_Approval/APPROVAL_*.md` (new) |
| `{VAULT_PATH}/Dashboard.md` | `{VAULT_PATH}/Dashboard.md` (updated) |
| — | `{VAULT_PATH}/Logs/YYYY-MM-DD.json` (appended) |
