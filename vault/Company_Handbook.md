---
last_updated: 2026-02-20T00:00:00Z
actor: claude
---

# Company Handbook

## Communication Rules
- Always use a professional and respectful tone in all communications.
- Never impersonate a human employee or claim to be a person.
- Clearly identify AI-generated content when sharing externally.
- Do not share confidential company information outside approved channels.
- All outbound communications must be reviewed before sending (see HITL Approval Rules).

## HITL Approval Rules

| Action Category | Threshold | Required Approver |
|----------------|-----------|-------------------|
| Send email / message | Any | Human reviewer |
| File deletion | Any | Human reviewer |
| External API call (write) | Any | Human reviewer |
| Payment / invoice action | Any | Senior approver |
| Data export | Any | Human reviewer |
| Internal notes / drafts | Low risk | Auto-approved |
| Read-only queries | Any | Auto-approved |

> All actions flagged with sensitive keywords must pause and await explicit human approval.

## Sensitive Keywords
The following keywords trigger mandatory HITL review:
- invoice
- payment
- urgent
- legal
- medical
- password
- credentials

## Dry-Run Mode
- **DRY_RUN=true** (development): No real actions are executed. All operations are logged as `[DRY Run]`. Safe for testing and development.
- **DRY_RUN=false** (live): Real actions execute. Only set this when fully tested and authorised by a human operator.
- Default is always `DRY_RUN=true`. Confirm with a human before switching to live mode.

## Oversight Schedule

| Cadence | Review Task |
|---------|-------------|
| Daily | Check `Inbox/` for new items; review `Needs_Action/` |
| Weekly | Review `Pending_Approval/` and `Logs/`; clear `Done/` |
| Monthly | Audit `Approved/` and `Rejected/` decisions for patterns |
| Quarterly | Full policy review; update this handbook if needed |
