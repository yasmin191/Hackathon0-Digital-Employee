# Skill Contract: process-vault

**Skill file**: `.claude/commands/process-vault.md`
**Command**: `/process-vault`
**Purpose**: Full read-reason-write cycle. Processes all pending ActionFiles, creates PlanFiles,
routes items to Done/ or Pending_Approval/, and updates Dashboard.md.

---

## Inputs

| Input | Source | Required | Description |
|-------|--------|----------|-------------|
| VAULT_PATH | env var | yes | Absolute path to the Obsidian vault root |
| DRY_RUN | env var | no | Default true; if true, log only, do not write or move files |

## Outputs

| Output | Location | Description |
|--------|----------|-------------|
| PlanFile(s) | $VAULT_PATH/Plans/PLAN_*.md | One plan per processed ActionFile |
| Moved ActionFiles | $VAULT_PATH/Done/ or Pending_Approval/ | Each ActionFile moved based on hitl_required |
| ApprovalRequest(s) | $VAULT_PATH/Pending_Approval/APPROVAL_*.md | Created for hitl_required=true items |
| Dashboard.md update | $VAULT_PATH/Dashboard.md | Status, pending count, recent activity updated |
| Log entries | $VAULT_PATH/Logs/YYYY-MM-DD.json | One entry per file processed |

## Behaviour

1. Read all `.md` files from `$VAULT_PATH/Needs_Action/`.
2. If Needs_Action/ is empty: update Dashboard.md with "No pending items"; log; exit 0.
3. For each ActionFile (in order of `priority` desc, then `received` asc):
   a. Parse YAML frontmatter; if invalid, log warning and skip (do not move).
   b. Reason about the content; produce a structured plan with `Objective`, `Reasoning`,
      and `Steps` checklist.
   c. Write PlanFile to `Plans/PLAN_<slug>_<timestamp>.md` with `source_action` linking back.
   d. If `hitl_required=false`:
      - Mark plan steps complete (where deterministic).
      - Move ActionFile to `Done/`.
      - Log: action_type=item_done.
   e. If `hitl_required=true`:
      - Write ApprovalRequest to `Pending_Approval/APPROVAL_<slug>_<timestamp>.md`.
      - Do NOT move ActionFile to Done/.
      - Log: action_type=approval_requested.
4. After all files processed:
   - Update Dashboard.md: pending count, recent activity list, last_updated timestamp.
   - Append summary log entry: action_type=process_vault_complete.

## Processing Order

ActionFiles MUST be processed in this order:
1. `priority: high` files first (financial, sensitive)
2. `priority: medium` files next
3. `priority: low` files last
4. Within the same priority: oldest `received` first (FIFO)

## Error conditions

| Condition | Behaviour |
|-----------|-----------|
| Needs_Action/ missing | Log error; exit non-zero |
| ActionFile has no frontmatter | Log warning; skip file; continue |
| Plans/ folder missing | Create it; continue |
| File move fails (permissions) | Log error for that file; continue with others |
| DRY_RUN=true | Log every intended action; write nothing; move nothing |

## HITL Gate Enforcement

Claude MUST check if an action would:
- Involve financial amounts (any mention of $, payment, invoice, transfer)
- Involve a new communication recipient
- Involve deletion of files outside the vault
- Contain any of the sensitive keywords from Company_Handbook.md

If YES to any: set `hitl_required=true` and route to Pending_Approval/.
This check is NON-NEGOTIABLE per constitution Principle II.

## Idempotency

If an ActionFile has already been processed (i.e., a PlanFile with matching `source_action`
already exists in Plans/), skip that ActionFile and log "already processed". Do not create
duplicate plans or approval requests.
