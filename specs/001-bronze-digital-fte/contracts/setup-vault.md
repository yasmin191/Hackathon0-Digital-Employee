# Skill Contract: setup-vault

**Skill file**: `.claude/commands/setup-vault.md`
**Command**: `/setup-vault`
**Purpose**: First-run skill. Creates the full vault folder structure and template files.

---

## Inputs

| Input | Source | Required | Description |
|-------|--------|----------|-------------|
| VAULT_PATH | env var | yes | Absolute path to the Obsidian vault root |
| DRY_RUN | env var | no | Default true; if true, log actions but create nothing |

## Outputs

| Output | Location | Description |
|--------|----------|-------------|
| Folder structure | $VAULT_PATH/ | Creates: Inbox, Needs_Action, Done, Plans, Pending_Approval, Approved, Rejected, Logs |
| Dashboard.md | $VAULT_PATH/Dashboard.md | Template dashboard (overwrite only if absent) |
| Company_Handbook.md | $VAULT_PATH/Company_Handbook.md | Template handbook (overwrite only if absent) |
| Log entry | $VAULT_PATH/Logs/YYYY-MM-DD.json | Records skill invocation and result |

## Behaviour

1. Read VAULT_PATH from environment; ERROR if absent.
2. If DRY_RUN=true: log each intended action; exit without creating files.
3. For each required folder: create if absent; skip silently if already exists.
4. For Dashboard.md: write template content if file absent; skip if already exists.
5. For Company_Handbook.md: write template content if file absent; skip if already exists.
6. Append one LogEntry to Logs/YYYY-MM-DD.json with action_type=setup_vault, result=success|failure.

## Error conditions

| Condition | Behaviour |
|-----------|-----------|
| VAULT_PATH not set | Log error to stderr; exit non-zero |
| VAULT_PATH does not exist | Attempt to create it; if permission denied, log error and exit |
| Dashboard.md already exists | Skip without overwriting |
| Company_Handbook.md already exists | Skip without overwriting |

## Idempotency

Running `/setup-vault` multiple times MUST be safe. Existing files and folders MUST NOT be
overwritten or deleted. The skill is safe to run on an existing vault.
