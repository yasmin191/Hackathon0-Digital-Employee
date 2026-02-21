# Skill Contract: triage-inbox

**Skill file**: `.claude/commands/triage-inbox.md`
**Command**: `/triage-inbox`
**Purpose**: Reads all files in Needs_Action/, categorises each by type and urgency,
and writes a triage summary to Dashboard.md.

---

## Inputs

| Input | Source | Required | Description |
|-------|--------|----------|-------------|
| VAULT_PATH | env var | yes | Absolute path to the Obsidian vault root |
| DRY_RUN | env var | no | Default true; if true, log only, do not modify Dashboard.md |

## Outputs

| Output | Location | Description |
|--------|----------|-------------|
| Dashboard.md update | $VAULT_PATH/Dashboard.md | Pending Items table refreshed with categorised items |
| Log entry | $VAULT_PATH/Logs/YYYY-MM-DD.json | Records each file triaged and the result |

## Behaviour

1. Read all `.md` files from `$VAULT_PATH/Needs_Action/`.
2. For each file:
   a. Parse YAML frontmatter to extract: `type`, `priority`, `received`, `hitl_required`.
   b. If frontmatter is missing or malformed: categorise as `general`, priority `medium`.
   c. Scan body for sensitive keywords (invoice, payment, urgent, legal, medical, password,
      credentials); if found, set `hitl_required: true` and `priority: high`.
3. Update the Pending Items table in Dashboard.md with all triaged files.
4. Update the `last_updated` frontmatter field in Dashboard.md.
5. Append one LogEntry per file to `Logs/YYYY-MM-DD.json`.

## Categorisation Rules

| Keyword(s) found | type assigned | priority | hitl_required |
|------------------|--------------|----------|---------------|
| invoice, payment | financial | high | true |
| urgent, asap | general | high | false |
| legal, medical, contract | sensitive | high | true |
| password, credentials, token | sensitive | high | true |
| (none) | general | medium | false |
| Frontmatter type=file_drop | file_drop | as-found | as-found |

## Error conditions

| Condition | Behaviour |
|-----------|-----------|
| Needs_Action/ empty | Write "No pending items" to Dashboard.md; log; exit 0 |
| File has invalid YAML frontmatter | Log warning; use defaults; continue |
| Dashboard.md absent | Create from template; then update |

## Idempotency

Running `/triage-inbox` multiple times on the same set of files produces the same Dashboard.md
output. It does NOT move or delete files from Needs_Action/.
