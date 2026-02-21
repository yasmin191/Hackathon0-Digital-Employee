---
id: 003
title: Bronze FTE Spec Creation
stage: spec
date: 2026-02-20
surface: agent
model: claude-sonnet-4-6
feature: 001-bronze-digital-fte
branch: 001-bronze-digital-fte
user: architext
command: /sp.specify
labels: ["spec","bronze","digital-fte","vault","watcher","agent-skills"]
links:
  spec: specs/001-bronze-digital-fte/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-bronze-digital-fte/spec.md
  - specs/001-bronze-digital-fte/checklists/requirements.md
  - history/prompts/001-bronze-digital-fte/003-bronze-fte-spec-creation.spec.prompt.md
tests:
  - null
---

## Prompt

based on constitution update specs

## Response snapshot

Created the Bronze Tier feature specification at `specs/001-bronze-digital-fte/spec.md` on
branch `001-bronze-digital-fte`.

Four user stories defined:

US1 (P1) — Vault Setup & Dashboard View: Obsidian vault with Dashboard.md, Company_Handbook.md,
and required folder structure (/Inbox, /Needs_Action, /Done, /Plans, /Pending_Approval, /Logs).

US2 (P2) — Automatic Event Detection via Watcher: One Watcher script (filesystem default,
Gmail optional) running as a supervised daemon, writing .md action files to /Needs_Action/
within 2 minutes of an event. Dry-run mode required.

US3 (P3) — Claude Reads and Acts on Vault Tasks: Claude reads /Needs_Action/, reasons, writes
plans to /Plans/, moves items to /Done/ or /Pending_Approval/ (for sensitive actions).
No external actions (MCP/email/payments) — vault-only output for Bronze.

US4 (P4) — AI Functionality as Agent Skills: All repeatable actions packaged as Claude Agent
Skills; each skill logs to /Logs/YYYY-MM-DD.json.

12 functional requirements, 6 key entities, 7 measurable success criteria, 6 assumptions.
All derived from the constitution (v1.0.0) and scoped strictly to Bronze tier.

Quality checklist: all items pass. No [NEEDS CLARIFICATION] markers needed.

## Outcome

- ✅ Impact: Bronze feature spec complete and ready for planning.
- 🧪 Tests: No automated tests at spec stage; quality checklist validated manually — all pass.
- 📁 Files: specs/001-bronze-digital-fte/spec.md, specs/001-bronze-digital-fte/checklists/requirements.md
- 🔁 Next prompts: /sp.plan to generate the Bronze implementation plan with Constitution Check.
- 🧠 Reflection: Filesystem Watcher chosen as default (no OAuth complexity); Gmail is an
  alternative. All Silver+ concerns (Ralph Wiggum, MCP, multi-agent) explicitly excluded.

## Evaluation notes (flywheel)

- Failure modes observed: create-new-feature.ps1 script errored on positional arg but branch
  was created successfully; spec dir created manually via PowerShell.
- Graders run and results (PASS/FAIL): quality checklist — all items PASS
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): ask user to confirm Watcher preference
  (filesystem vs Gmail) before running /sp.plan
