# Feature Specification: Bronze Digital FTE — Personal AI Employee (Foundation)

**Feature Branch**: `001-bronze-digital-fte`
**Created**: 2026-02-20
**Status**: Draft
**Input**: User description: "based on constitution update specs" (Bronze Tier only, per scope clarification)

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Vault Setup & Dashboard View (Priority: P1)

As a user, I open my Obsidian vault and immediately see a live Dashboard summarising
pending items, and I can read the Company Handbook that defines the agent's rules of engagement.

**Why this priority**: Without the vault structure, nothing else can function. This is the
foundation every other story depends on.

**Independent Test**: Create the vault with required folders and files. Open Obsidian, verify
`Dashboard.md` renders with the expected sections and `Company_Handbook.md` is present with
at least one rule defined. No code needs to run — the vault structure alone is the deliverable.

**Acceptance Scenarios**:

1. **Given** the vault is created, **When** I open Obsidian and navigate to `Dashboard.md`,
   **Then** I see sections for: Pending Items count, Recent Activity, and Active Alerts.
2. **Given** the vault is created, **When** I open `Company_Handbook.md`,
   **Then** I see at least one defined rule (e.g., "Flag any payment over $500 for approval").
3. **Given** the vault is created, **When** I inspect the folder structure,
   **Then** I see `/Inbox`, `/Needs_Action`, and `/Done` folders present.

---

### User Story 2 — Automatic Event Detection via Watcher (Priority: P2)

As a user, I want the system to automatically detect new incoming events (either new emails
flagged as important, or a file dropped into a watch folder) without me manually triggering
anything, so the agent can start working on them.

**Why this priority**: Detection is the entry point for all autonomous action. Without it,
the system requires manual prompting and is not an AI Employee.

**Independent Test**: Run the Watcher script. Trigger a new event (drop a test file into
the watched folder, or send a test email). Verify a corresponding `.md` action file appears
in `/Needs_Action/` within the configured check interval.

**Acceptance Scenarios**:

1. **Given** the Watcher is running, **When** a new important email arrives (or a file is
   dropped into the monitored folder), **Then** a new `.md` action file is created in
   `/Needs_Action/` within 2 minutes, containing the event summary and suggested actions.
2. **Given** the Watcher encounters a transient network error, **When** the error resolves,
   **Then** the Watcher resumes automatically without manual restart (via process manager).
3. **Given** `DRY_RUN=true` is set, **When** the Watcher detects an event,
   **Then** it logs the intended action to the console but does NOT write to the vault.

---

### User Story 3 — Claude Reads and Acts on Vault Tasks (Priority: P3)

As a user, I want Claude Code to read pending items from `/Needs_Action/`, reason about them,
and write a structured response or plan back into the vault (moving processed items to `/Done/`),
so I can see the agent's reasoning without it taking external actions.

**Why this priority**: This closes the loop from detection to reasoning to output — the core
Bronze capability. External actions (MCP, email sending) are Silver+; Bronze only requires
read-reason-write within the vault.

**Independent Test**: Place a sample action file in `/Needs_Action/`. Trigger Claude Code
against the vault. Verify the file is moved to `/Done/` and a response or plan `.md` file
is written with the agent's reasoning and suggested next steps.

**Acceptance Scenarios**:

1. **Given** an action file exists in `/Needs_Action/`, **When** Claude processes the vault,
   **Then** the file is moved to `/Done/` and a corresponding plan or response file is
   written to `/Plans/` or directly updated in `Dashboard.md`.
2. **Given** multiple action files exist, **When** Claude processes the vault,
   **Then** each file is handled independently and all are moved to `/Done/` on completion.
3. **Given** an action file references a sensitive action (e.g., payment),
   **Then** Claude writes an approval-request file to `/Pending_Approval/` instead of
   acting directly, and the item is NOT moved to `/Done/` until approved.

---

### User Story 4 — AI Functionality Packaged as Agent Skills (Priority: P4)

As a developer/operator, I want all repeatable AI actions (e.g., triage an inbox item,
draft a response, summarise the vault) to be packaged as Claude Agent Skills so they can
be invoked consistently and extended in future tiers.

**Why this priority**: Required by the constitution and hackathon rules for all tiers.
Skills make behaviour consistent and reusable.

**Independent Test**: Invoke each defined Agent Skill individually. Verify each skill
produces the expected structured output and completes without error.

**Acceptance Scenarios**:

1. **Given** the "triage-inbox" skill is invoked, **When** there are items in `/Needs_Action/`,
   **Then** it categorises each item by type (email, file, financial) and urgency, and writes
   a structured summary to `Dashboard.md`.
2. **Given** any Agent Skill is invoked, **When** it completes, **Then** a log entry is written
   to `/Logs/YYYY-MM-DD.json` with timestamp, skill name, and result.

---

### Edge Cases

- What happens when `/Needs_Action/` is empty when Claude runs? Claude writes a
  "No pending items" status update to `Dashboard.md` and exits cleanly.
- What happens when the Watcher detects a duplicate event (same email/file already processed)?
  Watcher checks a processed-IDs set and skips duplicates silently, logging the skip.
- What happens if the vault folder structure is missing at startup?
  The setup script (or first-run Agent Skill) creates all required folders before proceeding.
- What happens when `DRY_RUN` is not set and the environment is production?
  System defaults to `DRY_RUN=false`; all actions are live. User is warned during setup.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST create and maintain an Obsidian vault with the folder structure:
  `/Inbox`, `/Needs_Action`, `/Done`, `/Plans`, `/Pending_Approval`, `/Logs`.
- **FR-002**: The vault MUST contain `Dashboard.md` with sections for Pending Items, Recent
  Activity, and Active Alerts, updated after each Claude run.
- **FR-003**: The vault MUST contain `Company_Handbook.md` defining at least the HITL rules
  (approval thresholds, auto-approve conditions) and communication rules.
- **FR-004**: The system MUST include one working Watcher script (Gmail OR filesystem)
  that runs as a supervised daemon process and writes `.md` action files to `/Needs_Action/`.
- **FR-005**: All Watcher scripts MUST support a `--dry-run` / `DRY_RUN=true` mode that logs
  intended actions without writing to the vault or calling external APIs.
- **FR-006**: Claude Code MUST be able to read all files in `/Needs_Action/`, reason about
  each, and write structured plan/response files back to the vault.
- **FR-007**: Processed action files MUST be moved to `/Done/` upon successful handling.
- **FR-008**: Action files that require human approval MUST be written to `/Pending_Approval/`
  and MUST NOT be moved to `/Done/` until explicitly approved.
- **FR-009**: Every agent action MUST be logged in structured JSON format to
  `/Logs/YYYY-MM-DD.json` with fields: `timestamp`, `action_type`, `actor`, `result`.
- **FR-010**: All repeatable AI actions MUST be implemented as Claude Agent Skills.
- **FR-011**: The Watcher MUST recover automatically from transient failures (process manager
  restart); it MUST NOT require manual intervention for network blips or temporary API errors.
- **FR-012**: Credentials and secrets MUST NOT be stored in the vault or committed to version
  control; a `.env` file (gitignored) or OS secrets manager MUST be used.

### Key Entities

- **VaultItem**: An `.md` file in the vault representing a single action, plan, or log entry.
  Key attributes: `type` (email | file | financial | plan | log), `status` (pending | approved |
  done), `created`, `source`.
- **ActionFile**: A VaultItem in `/Needs_Action/` produced by a Watcher. Contains event summary,
  detected type, suggested actions, and a HITL flag if approval is required.
- **PlanFile**: A VaultItem written by Claude in `/Plans/` describing reasoning steps and
  outcomes for a given ActionFile.
- **ApprovalRequest**: A VaultItem in `/Pending_Approval/` blocking execution of a sensitive
  action until the user moves it to `/Approved/`.
- **LogEntry**: A JSON record in `/Logs/YYYY-MM-DD.json` capturing every agent action.
- **AgentSkill**: A reusable Claude Agent Skill definition (SKILL.md + invocation pattern)
  for a repeatable AI action.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new event (email or file drop) triggers an action file in `/Needs_Action/`
  within 2 minutes of the event occurring, without any manual intervention.
- **SC-002**: Claude successfully processes 100% of items in `/Needs_Action/` during a test
  run with 5 diverse action files and moves each to `/Done/` or `/Pending_Approval/` correctly.
- **SC-003**: The Watcher process survives a 5-minute network interruption and automatically
  resumes processing without manual restart.
- **SC-004**: `Dashboard.md` reflects the current vault state (pending count, last activity
  timestamp) within 60 seconds of Claude completing a processing run.
- **SC-005**: Zero credentials or secrets are found in vault markdown files or git history
  after a full setup and test run.
- **SC-006**: All defined Agent Skills execute without error in a clean environment given
  only the vault and a valid `.env` file.
- **SC-007**: Dry-run mode produces zero vault writes and zero external API calls, confirmed
  by inspecting vault state before and after a Watcher dry-run cycle.

---

## Assumptions

- **Watcher choice**: Filesystem Watcher is the default (simpler, no OAuth required).
  Gmail Watcher is an alternative if the user has Google API credentials ready.
- **Claude Code invocation**: Claude is triggered manually (or via cron) for Bronze;
  the Ralph Wiggum loop is Silver+.
- **Obsidian**: Used as the vault GUI; files are plain Markdown. No Obsidian plugins are
  required for Bronze functionality.
- **Process manager**: PM2 is assumed for Watcher daemon management; supervisord or systemd
  are acceptable alternatives.
- **No external actions**: Bronze does NOT send emails, post to social media, make payments,
  or call MCP servers. All output is vault-only.
- **Single user, single machine**: No multi-agent coordination is in scope.
