"""ProcessVaultSkill — orchestrates full vault processing cycle (T021-T024)."""
import json
import logging
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.skills.triage_inbox import TriageInboxSkill

logger = logging.getLogger(__name__)

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _slugify(name: str) -> str:
    """Convert a filename stem to a filesystem-safe slug."""
    slug = re.sub(r"[^\w\-]", "_", name)
    return slug[:80]  # cap length


class ProcessVaultSkill:
    """Orchestrates reading, planning, routing, and dashboard updates."""

    # ------------------------------------------------------------------
    # T021 — run()
    # ------------------------------------------------------------------

    def run(self, vault_path: Path, dry_run: bool) -> dict:
        """Process all ActionFiles in Needs_Action/ end-to-end.

        Flow:
          1. Triage → get classified items
          2. Sort by priority (high → medium → low), FIFO within each tier
          3. Skip items that already have a matching PlanFile (idempotency)
          4. For each item: write PlanFile then route to Done/ or Pending_Approval/
          5. Update Dashboard.md post-processing
          6. Append final log entry

        Returns:
            dict with keys: processed, skipped, routed_done, routed_approval
        """
        self._append_log_entry(
            vault_path=vault_path,
            action_type="skill_invoked",
            target=str(vault_path / "Needs_Action"),
            dry_run=dry_run,
            result="success",
        )
        triage_skill = TriageInboxSkill()
        triaged = triage_skill.run(vault_path=vault_path, dry_run=dry_run)

        if not triaged:
            logger.info("[process-vault] No items to process — vault is clean.")
            self._append_log_entry(
                vault_path=vault_path,
                action_type="process_vault_complete",
                target=str(vault_path / "Needs_Action"),
                dry_run=dry_run,
                result="success_empty",
            )
            self.update_dashboard_post_processing(vault_path=vault_path, dry_run=dry_run)
            return {"processed": 0, "skipped": 0, "routed_done": 0, "routed_approval": 0}

        # Sort: high → medium → low, preserve insertion order within tier
        sorted_items = sorted(
            triaged.items(),
            key=lambda kv: PRIORITY_ORDER.get(kv[1].get("priority", "medium"), 1),
        )

        counts = {"processed": 0, "skipped": 0, "routed_done": 0, "routed_approval": 0}

        for _filename, item in sorted_items:
            action_file: Path = item["path"]
            fm: dict = item.get("frontmatter", {})
            action_id = fm.get("id", action_file.stem)

            # Idempotency: skip if a PlanFile already references this action
            if self._plan_exists(vault_path, action_id):
                logger.info("Skipping %s — PlanFile already exists", action_file.name)
                counts["skipped"] += 1
                continue

            try:
                plan_path = self.write_plan_file(
                    vault_path=vault_path,
                    action_file=action_file,
                    frontmatter=fm,
                    dry_run=dry_run,
                )
                self.route_action_file(
                    vault_path=vault_path,
                    action_file=action_file,
                    frontmatter=fm,
                    plan_path=plan_path,
                    dry_run=dry_run,
                )
                counts["processed"] += 1
                if item.get("hitl_required"):
                    counts["routed_approval"] += 1
                else:
                    counts["routed_done"] += 1
            except Exception as exc:  # noqa: BLE001
                logger.error("Error processing %s: %s", action_file.name, exc)

        self._append_log_entry(
            vault_path=vault_path,
            action_type="process_vault_complete",
            target=str(vault_path / "Needs_Action"),
            dry_run=dry_run,
            result="success",
        )
        self.update_dashboard_post_processing(vault_path=vault_path, dry_run=dry_run)
        logger.info("[process-vault] Done. %s", counts)
        return counts

    # ------------------------------------------------------------------
    # T022 — write_plan_file()
    # ------------------------------------------------------------------

    def write_plan_file(
        self,
        vault_path: Path,
        action_file: Path,
        frontmatter: dict,
        dry_run: bool,
    ) -> Path:
        """Write a PlanFile to vault/Plans/ describing what should be done."""
        action_id = frontmatter.get("id", action_file.stem)
        slug = _slugify(action_file.stem)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        plan_id = f"PLAN_{slug}_{ts}"
        created = datetime.now(timezone.utc).isoformat(timespec="seconds")

        plans_dir = vault_path / "Plans"
        plans_dir.mkdir(parents=True, exist_ok=True)
        plan_path = plans_dir / f"{plan_id}.md"

        if dry_run:
            logger.info("[DRY RUN] Would write PlanFile: %s", plan_path)
            self._append_log_entry(
                vault_path=vault_path,
                action_type="plan_created",
                target=str(plan_path),
                dry_run=dry_run,
                result="dry_run",
            )
            return plan_path

        item_type = frontmatter.get("type", "unknown")
        source_name = frontmatter.get("source", action_file.name)

        fm_block = (
            "---\n"
            f"id: {plan_id}\n"
            "type: plan\n"
            f"source_action: {action_id}\n"
            "status: pending\n"
            f"created: {created}\n"
            "actor: claude\n"
            "---\n"
        )
        body = (
            "\n"
            "## Objective\n\n"
            f"Process `{source_name}` (action type: {item_type}) from the Inbox.\n\n"
            "## Reasoning\n\n"
            "This action file was detected by the FileSystemWatcher and triaged by "
            "the triage-inbox skill. The item requires review and follow-up.\n\n"
            "## Steps\n\n"
            "1. Review the source file content in the ActionFile\n"
            "2. Determine the appropriate next action\n"
            "3. Complete the task and move to Done/\n\n"
            "## Outcome\n\n"
            "_To be filled after processing._\n"
        )

        plan_path.write_text(fm_block + body, encoding="utf-8")
        logger.info("PlanFile written: %s", plan_path.name)

        self._append_log_entry(
            vault_path=vault_path,
            action_type="plan_created",
            target=str(plan_path),
            dry_run=dry_run,
            result="success",
        )
        return plan_path

    # ------------------------------------------------------------------
    # T023 — route_action_file()
    # ------------------------------------------------------------------

    def route_action_file(
        self,
        vault_path: Path,
        action_file: Path,
        frontmatter: dict,
        plan_path: Path,
        dry_run: bool,
    ) -> None:
        """Route ActionFile to Done/ (non-HITL) or Pending_Approval/ (HITL)."""
        hitl_raw = frontmatter.get("hitl_required", "false")
        hitl_required = hitl_raw.lower() in ("true", "yes", "1")

        if not hitl_required:
            # Move to Done/
            done_dir = vault_path / "Done"
            done_dir.mkdir(parents=True, exist_ok=True)
            dest = done_dir / action_file.name

            if dry_run:
                logger.info("[DRY RUN] Would move %s → Done/", action_file.name)
            else:
                shutil.move(str(action_file), str(dest))
                logger.info("Moved %s → Done/", action_file.name)

            self._append_log_entry(
                vault_path=vault_path,
                action_type="item_done",
                target=str(dest),
                dry_run=dry_run,
                result="dry_run" if dry_run else "success",
            )
        else:
            # Write ApprovalRequest to Pending_Approval/
            action_id = frontmatter.get("id", action_file.stem)
            slug = _slugify(action_file.stem)
            ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            approval_id = f"APPROVAL_{slug}_{ts}"
            created = datetime.now(timezone.utc).isoformat(timespec="seconds")
            expires = (
                datetime.now(timezone.utc) + timedelta(hours=24)
            ).isoformat(timespec="seconds")

            pending_dir = vault_path / "Pending_Approval"
            pending_dir.mkdir(parents=True, exist_ok=True)
            approval_path = pending_dir / f"{approval_id}.md"

            if dry_run:
                logger.info(
                    "[DRY RUN] Would write ApprovalRequest: %s", approval_path
                )
            else:
                fm_block = (
                    "---\n"
                    f"id: {approval_id}\n"
                    "type: approval_request\n"
                    f"action_type: {frontmatter.get('type', 'unknown')}\n"
                    f"source_action: {action_id}\n"
                    f"source_plan: {plan_path.name}\n"
                    "status: pending\n"
                    f"created: {created}\n"
                    f"expires: {expires}\n"
                    "actor: claude\n"
                    "---\n"
                )
                body = (
                    "\n"
                    "## What Requires Approval\n\n"
                    f"Action `{action_id}` contains sensitive content and requires "
                    "human approval before proceeding.\n\n"
                    "## Details\n\n"
                    f"- **Source file**: `{frontmatter.get('source', action_file.name)}`\n"
                    f"- **Priority**: {frontmatter.get('priority', 'medium')}\n"
                    f"- **Received**: {frontmatter.get('received', '—')}\n"
                    f"- **Plan**: `{plan_path.name}`\n\n"
                    "## To Approve\n\n"
                    f"Move this file (`{approval_id}.md`) to `vault/Approved/`\n\n"
                    "## To Reject\n\n"
                    f"Move this file (`{approval_id}.md`) to `vault/Rejected/`\n"
                )
                approval_path.write_text(fm_block + body, encoding="utf-8")
                logger.info("ApprovalRequest written: %s", approval_path.name)

            self._append_log_entry(
                vault_path=vault_path,
                action_type="approval_requested",
                target=str(approval_path),
                dry_run=dry_run,
                result="dry_run" if dry_run else "success",
            )

    # ------------------------------------------------------------------
    # T024 — update_dashboard_post_processing()
    # ------------------------------------------------------------------

    def update_dashboard_post_processing(
        self, vault_path: Path, dry_run: bool
    ) -> None:
        """Update Dashboard.md with live counts and a new Recent Activity entry."""
        dashboard_path = vault_path / "Dashboard.md"
        if not dashboard_path.exists():
            logger.warning("Dashboard.md not found — skipping post-processing update")
            return

        needs_action_count = len(list((vault_path / "Needs_Action").glob("*.md")))
        pending_approval_count = len(list((vault_path / "Pending_Approval").glob("*.md")))
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")

        if dry_run:
            logger.info(
                "[DRY RUN] Would update Dashboard.md — Needs_Action=%d, Pending_Approval=%d",
                needs_action_count,
                pending_approval_count,
            )
            return

        text = dashboard_path.read_text(encoding="utf-8")

        # Update frontmatter
        text = re.sub(
            r"^(last_updated:\s*).*$", f"\\g<1>{now_iso}", text, flags=re.MULTILINE
        )

        # Update Status counts
        text = re.sub(
            r"(\*\*Pending Items\*\*:\s*)\d+", f"\\g<1>{needs_action_count}", text
        )
        text = re.sub(
            r"(\*\*Awaiting Approval\*\*:\s*)\d+",
            f"\\g<1>{pending_approval_count}",
            text,
        )

        # Prepend to Recent Activity (keep last 10 entries)
        new_entry = f"- process-vault completed at {now_iso}"

        def _insert_activity(match: re.Match) -> str:  # type: ignore[type-arg]
            block = match.group(0)
            # Extract existing bullet lines
            lines = re.findall(r"^- .+$", block, flags=re.MULTILINE)
            lines.insert(0, new_entry)
            lines = lines[:10]  # trim to 10
            return "## Recent Activity\n" + "\n".join(lines) + "\n"

        text = re.sub(
            r"## Recent Activity\n.*?(?=\n## |\Z)",
            _insert_activity,
            text,
            flags=re.DOTALL,
        )

        dashboard_path.write_text(text, encoding="utf-8")
        logger.info("Dashboard.md updated post-processing.")

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _plan_exists(self, vault_path: Path, action_id: str) -> bool:
        """Return True if a PlanFile already references this action_id."""
        plans_dir = vault_path / "Plans"
        if not plans_dir.exists():
            return False
        for plan_file in plans_dir.glob("*.md"):
            try:
                text = plan_file.read_text(encoding="utf-8")
                if f"source_action: {action_id}" in text:
                    return True
            except OSError:
                pass
        return False

    def _append_log_entry(
        self,
        *,
        vault_path: Path,
        action_type: str,
        target: str,
        dry_run: bool,
        result: str,
    ) -> None:
        log_dir = vault_path / "Logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / f"{datetime.now(timezone.utc).date().isoformat()}.json"
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "action_type": action_type,
            "actor": "claude",
            "target": target,
            "parameters": {"dry_run": dry_run},
            "approval_status": "not_required",
            "approved_by": None,
            "result": result,
        }
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
