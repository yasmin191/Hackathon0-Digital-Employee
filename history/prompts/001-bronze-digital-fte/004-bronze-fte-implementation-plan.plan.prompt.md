---
id: 004
title: Bronze FTE Implementation Plan
stage: plan
date: 2026-02-20
surface: agent
model: claude-sonnet-4-6
feature: 001-bronze-digital-fte
branch: 001-bronze-digital-fte
user: architext
command: /sp.plan
labels: ["plan","bronze","digital-fte","watcher","agent-skills","vault","python"]
links:
  spec: specs/001-bronze-digital-fte/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/001-bronze-digital-fte/plan.md
  - specs/001-bronze-digital-fte/research.md
  - specs/001-bronze-digital-fte/data-model.md
  - specs/001-bronze-digital-fte/quickstart.md
  - specs/001-bronze-digital-fte/contracts/setup-vault.md
  - specs/001-bronze-digital-fte/contracts/triage-inbox.md
  - specs/001-bronze-digital-fte/contracts/process-vault.md
  - CLAUDE.md (updated by agent context script)
tests:
  - null
---

## Prompt

(empty — /sp.plan invoked with no arguments)

## Response snapshot

Ran full /sp.plan workflow for branch 001-bronze-digital-fte. All Phase 0 and Phase 1
artifacts generated.

**setup-plan.ps1 output**: plan.md copied from template; JSON paths confirmed.

**Phase 0 — research.md**:
- Language: Python 3.13 with uv
- Watcher: watchdog library + BaseWatcher ABC pattern from hackathon blueprint
- Process manager: PM2 (Windows-compatible, hackathon-recommended)
- Dry-run: DRY_RUN env var defaulting to true
- Logging: Custom NDJSONHandler writing to Logs/YYYY-MM-DD.json (stdlib only)
- Retry: with_retry() decorator, max 3 attempts, base 1s, cap 60s
- Agent Skills: .claude/commands/*.md (existing project convention)
- Dependencies: watchdog >=4.0, python-dotenv >=1.0 (Bronze only)

**Constitution Check**: All 8 gates PASS.

**Phase 1 artifacts**:
- plan.md: Full Technical Context + Constitution Check + source structure (single project)
- data-model.md: All entity schemas (VaultItem, ActionFile, PlanFile, ApprovalRequest,
  LogEntry, Dashboard, Company_Handbook, AgentSkill) with state machine and folder layout
- contracts/setup-vault.md: Inputs, outputs, behaviour, error conditions, idempotency
- contracts/triage-inbox.md: Categorisation rules, HITL keyword detection, error conditions
- contracts/process-vault.md: Full processing cycle contract including HITL gate enforcement
- quickstart.md: 8-step setup guide with Bronze validation checklist (SC-001 through SC-007)

**Agent context update**: CLAUDE.md updated with Python 3.13, watchdog, python-dotenv.

## Outcome

- ✅ Impact: Complete implementation plan ready; all design artifacts in place.
- 🧪 Tests: No automated tests at plan stage; Constitution Check manual gate — all PASS.
- 📁 Files: 7 new files + CLAUDE.md updated
- 🔁 Next prompts: /sp.tasks to generate dependency-ordered task list for implementation
- 🧠 Reflection: Filesystem watcher chosen (no OAuth); Ralph Wiggum and MCP explicitly
  excluded per Bronze scope. Manual Claude invocation is acceptable Bronze UX.

## Evaluation notes (flywheel)

- Failure modes observed: plan.md required Read before Write (tool rule); resolved by reading
  first. Research background agent was still running when plan work began — used hackathon
  document as primary source, which was sufficient.
- Graders run and results (PASS/FAIL): Constitution Check — all 8 gates PASS
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): run /sp.tasks to generate tasks.md
