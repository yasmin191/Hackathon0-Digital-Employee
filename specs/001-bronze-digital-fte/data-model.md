# Data Model: Bronze Digital FTE — Personal AI Employee

**Branch**: `001-bronze-digital-fte` | **Date**: 2026-02-20

All "data" in this system is plain Markdown files (`.md`) and JSON log lines in the Obsidian
vault. There is no database. This document defines the file schema for each entity.

---

## Entity: VaultItem (base)

All vault files share this YAML frontmatter schema:

```yaml
---
id: <string>          # Unique identifier: TYPE_<source-slug>_<YYYYMMDD-HHMMSS>
type: <enum>          # See subtypes below
status: <enum>        # pending | in_progress | approved | done | rejected
created: <ISO 8601>   # When the file was created (by Watcher or agent)
updated: <ISO 8601>   # Last modified timestamp
actor: <string>       # Who created/last modified: "watcher" | "claude" | "human"
---
```

**State machine**:
```
pending → in_progress → done
pending → in_progress → approved → done   (HITL path)
pending → rejected                         (denied by human)
```

---

## Entity: ActionFile

**Location**: `vault/Needs_Action/TYPE_<slug>_<timestamp>.md`
**Created by**: Watcher scripts
**Consumed by**: Claude (process-vault skill)

```yaml
---
id: FILE_invoice_2026-02-20-143022
type: file_drop          # file_drop | email | general
source: invoice.pdf      # original filename or email sender
received: 2026-02-20T14:30:22Z
priority: medium         # high | medium | low
status: pending
hitl_required: false     # true if action requires human approval
actor: watcher
---

## Summary
<One-paragraph description of what was detected>

## Suggested Actions
- [ ] Review and categorise
- [ ] Create plan if action required
```

**Validation rules**:
- `id` MUST be globally unique within the vault
- `received` MUST be ISO 8601 UTC
- `hitl_required: true` MUST be set if the action involves payment, new contact, or bulk send
- File MUST be moved to `Done/` or `Pending_Approval/` by Claude; never deleted

---

## Entity: PlanFile

**Location**: `vault/Plans/PLAN_<slug>_<timestamp>.md`
**Created by**: Claude (process-vault skill)

```yaml
---
id: PLAN_invoice_2026-02-20-143100
type: plan
source_action: FILE_invoice_2026-02-20-143022   # links back to ActionFile id
status: pending
created: 2026-02-20T14:31:00Z
updated: 2026-02-20T14:31:00Z
actor: claude
---

## Objective
<What Claude determined needs to happen>

## Reasoning
<Claude's analysis of the action file>

## Steps
- [x] Step completed
- [ ] Step pending (REQUIRES APPROVAL if hitl_required)

## Outcome
<Filled in after processing is complete>
```

---

## Entity: ApprovalRequest

**Location**: `vault/Pending_Approval/APPROVAL_<slug>_<timestamp>.md`
**Created by**: Claude (when `hitl_required: true`)
**Resolved by**: Human (move to `vault/Approved/` or `vault/Rejected/`)

```yaml
---
id: APPROVAL_payment_2026-02-20-150000
type: approval_request
action_type: payment | email_send | file_delete | bulk_send
source_plan: PLAN_invoice_2026-02-20-143100
status: pending             # pending | approved | rejected
created: 2026-02-20T15:00:00Z
expires: 2026-02-21T15:00:00Z   # 24-hour expiry
actor: claude
---

## What Requires Approval
<Plain-English description of the proposed action>

## Details
- **Action**: <e.g., Send email to client@example.com>
- **Amount**: <if financial>
- **Recipient**: <if communication>

## To Approve
Move this file to `vault/Approved/`.

## To Reject
Move this file to `vault/Rejected/`.
```

**Validation rules**:
- MUST include `expires` 24 hours from creation
- MUST NOT be auto-approved by Claude regardless of amount
- Claude MUST poll `Approved/` folder before executing gated action

---

## Entity: LogEntry

**Location**: `vault/Logs/YYYY-MM-DD.json` (NDJSON — one JSON object per line)
**Created by**: All components (Watcher, Claude skills)

```json
{
  "timestamp": "2026-02-20T14:30:22Z",
  "action_type": "file_detected | action_created | plan_created | approval_requested | item_done | skill_invoked",
  "actor": "watcher | claude | human",
  "target": "vault/Needs_Action/FILE_invoice_2026-02-20-143022.md",
  "parameters": {},
  "approval_status": "auto | pending | approved | rejected | not_required",
  "approved_by": "system | human | null",
  "result": "success | failure | skipped",
  "detail": "Optional free-text detail"
}
```

**Validation rules**:
- `timestamp` MUST be ISO 8601 UTC
- `actor` MUST be one of the three defined values
- Each line MUST be valid JSON parseable independently (NDJSON format)
- File MUST be created if absent; lines MUST be appended, never overwritten

---

## Entity: Dashboard (singleton)

**Location**: `vault/Dashboard.md`
**Created by**: setup-vault skill (initial); updated by Claude after each processing run

```markdown
---
last_updated: 2026-02-20T14:35:00Z
actor: claude
---

# AI Employee Dashboard

## Status
- **Watcher**: Running (last event: 2026-02-20 14:30)
- **Pending Items**: 2
- **Awaiting Approval**: 0

## Pending Items
| File | Type | Priority | Received |
|------|------|----------|----------|
| FILE_invoice_... | file_drop | medium | 2026-02-20 14:30 |

## Recent Activity
- [2026-02-20 14:31] Plan created for FILE_invoice_...
- [2026-02-20 14:25] Watcher started (dry_run=false)

## Active Alerts
- None
```

---

## Entity: Company_Handbook (singleton)

**Location**: `vault/Company_Handbook.md`
**Created by**: setup-vault skill; edited by human

```markdown
# Company Handbook — Rules of Engagement

## Communication Rules
- Always be professional and concise in all communications.
- Never impersonate the user without explicit approval.

## HITL Approval Rules
| Action Category | Auto-Approve Threshold | Always Requires Approval |
|----------------|----------------------|--------------------------|
| File operations | Create, read within vault | Delete, move outside vault |
| Emails | None (Bronze: no sending) | All sends (Silver+) |
| Payments | None (Bronze: no payments) | All payments (Silver+) |

## Sensitive Keywords
Flag any item containing: invoice, payment, urgent, legal, medical, password, credentials

## Dry-Run Mode
DRY_RUN=true during development. Set to false only after full vault validation.
```

---

## Entity: AgentSkill

**Location**: `.claude/commands/<skill-name>.md`
**Format**: Markdown prompt file invokable via `/skill-name` in Claude Code

Each skill file MUST have:
- A title comment naming the skill
- A `## User Input` section
- An `## Outline` section with step-by-step instructions
- A reference to vault paths it reads/writes

**Skills defined for Bronze**:

| Skill Name | Command | Reads | Writes |
|------------|---------|-------|--------|
| setup-vault | `/setup-vault` | nothing | vault structure, Dashboard.md, Company_Handbook.md |
| triage-inbox | `/triage-inbox` | `Needs_Action/` | `Dashboard.md`, `Logs/` |
| process-vault | `/process-vault` | `Needs_Action/` | `Plans/`, `Pending_Approval/`, `Done/`, `Dashboard.md`, `Logs/` |

---

## Vault Folder Structure (complete)

```text
vault/
├── Dashboard.md           # Singleton — agent updates after each run
├── Company_Handbook.md    # Singleton — human-defined rules
├── Inbox/                 # Optional staging (human drops files here)
├── Needs_Action/          # Watcher writes; Claude reads and clears
├── Plans/                 # Claude writes plan files
├── Pending_Approval/      # Claude writes HITL approval requests
├── Approved/              # Human moves files here to approve
├── Rejected/              # Human moves files here to reject
├── Done/                  # Claude moves completed items here
└── Logs/                  # NDJSON log files: YYYY-MM-DD.json
```

**Git strategy for vault**:
- Commit `Dashboard.md` and `Company_Handbook.md` as templates (empty/example state)
- `.gitignore` all processing folders' contents (`Needs_Action/*`, `Done/*`, `Logs/*`, etc.)
- Never commit real personal data

---

## State Transitions Summary

```
[External event]
      │
      ▼
 Watcher detects
      │
      ▼
 ActionFile created → vault/Needs_Action/   (status: pending)
      │
      ▼
 Claude reads (process-vault skill)
      │
      ├─ hitl_required=false ──→ PlanFile created → vault/Plans/
      │                               │
      │                               ▼
      │                          Item moved → vault/Done/   (status: done)
      │
      └─ hitl_required=true ───→ ApprovalRequest → vault/Pending_Approval/   (status: pending)
                                       │
                            ┌──────────┴──────────┐
                            ▼                     ▼
                     Human approves         Human rejects
                            │                     │
                            ▼                     ▼
                     vault/Approved/        vault/Rejected/
                            │
                            ▼
                     Claude executes → vault/Done/   (status: done)
```
