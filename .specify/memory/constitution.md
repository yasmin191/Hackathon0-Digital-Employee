<!--
SYNC IMPACT REPORT
==================
Version change: (new file — no prior version) → 1.0.0
Version bump type: MAJOR — initial ratification of governance principles.

Added sections:
  - Core Principles (I through VII)
  - Security & Privacy Standards
  - Development Workflow & Quality Gates
  - Governance

Modified principles: N/A (first version)
Removed sections: N/A (first version)

Templates reviewed for consistency:
  ✅ .specify/templates/plan-template.md  — Constitution Check section aligns with principles below
  ✅ .specify/templates/spec-template.md  — Functional/NFR requirements sections align with principles
  ✅ .specify/templates/tasks-template.md — Phase structure matches HITL, Observability & Security principles
  ✅ .claude/commands/sp.constitution.md  — Generic; no agent-specific stale references found

Deferred TODOs: none
-->

# Digital FTE — Personal AI Employee Constitution

## Core Principles

### I. Local-First, Privacy-Centric

All sensitive data (credentials, banking information, WhatsApp sessions, personal communications)
MUST reside on the local machine. The Obsidian vault is the authoritative state store and audit
record. Secrets MUST NEVER be committed to version control, synced to untrusted cloud storage,
or passed through external services unnecessarily. Environment variables and OS-native secrets
managers (e.g., macOS Keychain, Windows Credential Manager) MUST be used for all credentials.
A `.env` file, if used, MUST be listed in `.gitignore` immediately upon creation.

**Rationale:** The system handles banking, email, and personal communications. A breach of
confidentiality or data loss could have severe personal and legal consequences. Local-first
architecture minimises the blast radius of any single third-party service failure.

### II. Human-in-the-Loop (HITL) Is Non-Negotiable for Sensitive Actions

The AI agent MUST NOT autonomously execute irreversible or high-risk actions. A file-based
approval workflow MUST gate the following categories:

- Any payment or financial transaction to a new payee, or any payment ≥ $100
- Sending messages to new contacts via any channel
- Bulk sends (email, social media, messaging)
- Legal, medical, or contractual actions
- Deletion or movement of files outside the vault
- Any action flagged as emotionally sensitive (condolences, conflict resolution)

Auto-approval thresholds (e.g., recurring payments < $50 to known payees, scheduled social posts)
MUST be explicitly defined in `Company_Handbook.md` and reviewed monthly.

**Rationale:** The agent acts in the user's name and with the user's credentials. Irreversible
actions demand human sign-off. The approval pattern (`/Pending_Approval → /Approved → execute`)
provides a clear, auditable gate.

### III. Autonomous Operation via Watchers + Ralph Wiggum Loop

The system MUST be reactive, not poll-on-demand. Lightweight Python Sentinel (Watcher) scripts
MUST run as managed daemon processes (PM2, supervisord, or systemd) to detect external events
(Gmail, WhatsApp, filesystem drops, bank feeds) and materialise them as `.md` action files in
`/Needs_Action/`. The Ralph Wiggum Stop hook MUST be used to keep Claude iterating on multi-step
tasks until completion (file moves to `/Done/`) or maximum iteration count is reached.

All Watcher scripts MUST:
- Extend `BaseWatcher` and implement `check_for_updates()` and `create_action_file()`
- Support a `--dry-run` flag that logs intended actions without executing
- Be supervised by a process manager for auto-restart and log capture
- Implement exponential backoff retry for transient API errors

**Rationale:** Claude Code cannot listen to the internet 24/7. Watchers solve the event-detection
problem; the Ralph Wiggum loop solves the "lazy agent" premature-exit problem.

### IV. Agent Skills as the Unit of AI Functionality

All AI-driven capabilities MUST be packaged as Claude Agent Skills. Skills provide:
- Instant on-boarding (equivalent to a human's ramp-up period)
- Reusability and composability across tiers (Bronze → Platinum)
- Versioned, testable units of behaviour

No AI logic MUST exist solely as ad-hoc prompts. Every repeatable AI action (e.g., invoice
generation, CEO briefing, email triage) MUST be an Agent Skill before the feature is considered
complete.

**Rationale:** Agent Skills are the "headcount" equivalent in the Digital FTE model. Packaging
logic as Skills enables exponential scaling (instant duplication) and consistent behaviour
(99%+ consistency target).

### V. Comprehensive Audit Logging

Every action the agent takes MUST be logged in structured JSON format to
`/Vault/Logs/YYYY-MM-DD.json` and retained for a minimum of 90 days. Required log fields:

```
timestamp, action_type, actor, target, parameters, approval_status, approved_by, result
```

Log rotation and archival MUST be handled automatically by the Orchestrator or a scheduled task.
Logs MUST be readable by the CEO Briefing skill for weekly audit summaries.

**Rationale:** The user is legally and ethically accountable for all agent actions. An immutable
audit trail is required for compliance, debugging, and the "Monday Morning CEO Briefing" feature.

### VI. Graceful Degradation & Error Recovery

The system MUST degrade gracefully when components fail:
- **Transient failures** (network, API rate limits): exponential backoff retry (max 3 attempts,
  base 1 s, cap 60 s); escalate to human alert on exhaustion.
- **Authentication failures**: pause affected operations immediately; alert human; do NOT retry
  with stale tokens.
- **Payment API failures**: NEVER retry payments automatically; always require fresh human approval.
- **Claude Code unavailable**: Watchers continue collecting; queue grows; process on recovery.
- **Vault locked**: Write to a temporary staging folder; sync on vault availability.

A `watchdog.py` process MUST monitor all daemon processes and restart them on failure, notifying
the human via the Dashboard.

**Rationale:** Autonomous systems will fail. Predictable degradation prevents silent failures
that could lead to missed client communications or financial errors.

### VII. Simplicity and Incremental Delivery (YAGNI)

The project follows a tiered delivery model (Bronze → Silver → Gold → Platinum). Each tier MUST
be independently deployable and demonstrable before the next tier begins. Complexity MUST be
justified: add a component only when the current tier requires it. The Constitution Check gate in
`plan.md` MUST pass before implementation begins on any new feature.

Do not build for hypothetical future requirements. Three clear lines of explicit code are
preferred over a premature abstraction.

**Rationale:** Hackathon constraints and real-world deployment risk both favour the smallest
viable working system at each stage. Over-engineering early tiers delays demonstrable value.

## Security & Privacy Standards

- **Credential Storage**: Use `.env` (gitignored) for local development; OS secrets manager for
  production. Rotate all credentials monthly and after any suspected breach.
- **Sandboxing**: A `DEV_MODE` flag MUST prevent real external actions during development. All
  action scripts MUST support `--dry-run`.
- **Rate Limiting**: Enforce hard caps per hour (e.g., max 10 outbound emails, max 3 payments)
  configurable in `Company_Handbook.md`.
- **Vault Sync (Platinum)**: Only markdown/state files sync. Secrets (`.env`, tokens, WhatsApp
  sessions, banking credentials) MUST NEVER be included in vault sync.
- **Claim-by-Move Rule (Platinum)**: First agent to move an item from `/Needs_Action/` to
  `/In_Progress/<agent>/` owns it; other agents MUST ignore it to prevent double-execution.
- **Permission Boundaries**: Defined per action category in `Company_Handbook.md`; reviewed monthly.

## Development Workflow & Quality Gates

1. **Spec before code**: Every feature begins with a `spec.md` capturing user stories with
   acceptance scenarios. No implementation starts without an approved spec.
2. **Constitution Check** (in `plan.md`): All plans MUST pass a constitution alignment review
   before Phase 0 research proceeds.
3. **Tier gate**: Each hackathon tier (Bronze/Silver/Gold/Platinum) MUST be fully demonstrated
   before work on the next tier begins.
4. **Dry-run first**: All new Watcher or MCP integrations MUST be validated in `--dry-run` mode
   before live execution.
5. **Oversight schedule**: Daily 2-min dashboard check; weekly 15-min log review; monthly
   permission audit; quarterly security and access review.
6. **Documentation**: Every Agent Skill MUST include a README with setup instructions. The project
   MUST include a demo video for hackathon submission.

## Governance

This Constitution supersedes all other practices. Amendments require:
1. A written proposal describing the change and its rationale.
2. Version increment per the policy below.
3. A Sync Impact Report (prepended as an HTML comment) documenting affected templates and files.
4. Migration plan if existing Skills or Watcher scripts are affected.

**Versioning Policy**:
- MAJOR: Backward-incompatible principle removals or redefinitions.
- MINOR: New principle or section added, or materially expanded guidance.
- PATCH: Clarifications, wording fixes, non-semantic refinements.

**Compliance Review**: All PRs and plan reviews MUST include a Constitution Check verifying
alignment with the principles above. Complexity violations MUST be justified in `plan.md` using
the Complexity Tracking table.

**Runtime Guidance**: See `Company_Handbook.md` (Obsidian vault) for agent-facing rules of
engagement, auto-approval thresholds, and subscription audit rules.

**Version**: 1.0.0 | **Ratified**: 2026-02-20 | **Last Amended**: 2026-02-20
