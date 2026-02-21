"""Skill: setup-vault — first-run vault initialisation (US1)."""
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from src.utils.logging import get_vault_logger

VAULT_FOLDERS = [
    "Inbox",
    "Needs_Action",
    "Done",
    "Plans",
    "Pending_Approval",
    "Approved",
    "Rejected",
    "Logs",
]

SENSITIVE_KEYWORDS = [
    "invoice", "payment", "urgent", "legal", "medical", "password", "credentials",
]


class SetupVaultSkill:
    """Create vault folder structure and write template files if absent."""

    def run(self, vault_path: Path, dry_run: bool = True) -> dict:
        """Initialise the vault.

        Parameters
        ----------
        vault_path : Path
            Absolute path to the Obsidian vault root.
        dry_run : bool
            If True, log intended actions without writing anything.

        Returns
        -------
        dict
            Summary with keys: folders_created, files_written, skipped, errors.
        """
        vault_logger = get_vault_logger(vault_path / "Logs")
        result: dict = {"folders_created": [], "files_written": [], "skipped": [], "errors": []}

        # --- Create folders ---
        for folder_name in VAULT_FOLDERS:
            folder = vault_path / folder_name
            if folder.exists():
                result["skipped"].append(str(folder))
            else:
                if dry_run:
                    vault_logger.info(
                        "[DRY RUN] Would create folder: %s",
                        folder,
                        extra={"action_type": "setup_vault", "actor": "claude",
                               "target": str(folder), "parameters": {},
                               "approval_status": "not_required", "approved_by": None},
                    )
                else:
                    folder.mkdir(parents=True, exist_ok=True)
                    result["folders_created"].append(str(folder))

        # --- Write template files ---
        if not dry_run:
            _wrote = write_dashboard_template(vault_path, dry_run=False)
            if _wrote:
                result["files_written"].append("Dashboard.md")
            else:
                result["skipped"].append("Dashboard.md")

            _wrote = write_handbook_template(vault_path, dry_run=False)
            if _wrote:
                result["files_written"].append("Company_Handbook.md")
            else:
                result["skipped"].append("Company_Handbook.md")
        else:
            vault_logger.info(
                "[DRY RUN] Would write Dashboard.md and Company_Handbook.md if absent",
                extra={"action_type": "setup_vault", "actor": "claude",
                       "target": str(vault_path), "parameters": {},
                       "approval_status": "not_required", "approved_by": None},
            )

        # --- Log completion ---
        summary_msg = (
            f"setup_vault complete: folders_created={len(result['folders_created'])}, "
            f"files_written={len(result['files_written'])}, skipped={len(result['skipped'])}"
        )
        vault_logger.info(
            summary_msg,
            extra={"action_type": "skill_invoked", "actor": "claude",
                   "target": str(vault_path), "parameters": {"dry_run": dry_run},
                   "approval_status": "not_required", "approved_by": None},
        )
        return result


def write_dashboard_template(vault_path: Path, dry_run: bool = True) -> bool:
    """Write Dashboard.md template if the file does not already exist.

    Returns True if the file was written, False if it was skipped.
    """
    dashboard = vault_path / "Dashboard.md"
    if dashboard.exists() and dashboard.stat().st_size > 0:
        return False
    if dry_run:
        logging.info("[DRY RUN] Would write %s", dashboard)
        return False

    now = datetime.now(tz=timezone.utc).isoformat()
    content = f"""---
last_updated: {now}
actor: claude
---

# AI Employee Dashboard

## Status
- **Watcher**: Not started
- **Pending Items**: 0
- **Awaiting Approval**: 0

## Pending Items
| File | Type | Priority | Received |
|------|------|----------|----------|
| — | — | — | — |

## Recent Activity
- System initialised at {now}

## Active Alerts
- None
"""
    dashboard.write_text(content, encoding="utf-8")
    return True


def write_handbook_template(vault_path: Path, dry_run: bool = True) -> bool:
    """Write Company_Handbook.md template if the file does not already exist.

    Returns True if the file was written, False if it was skipped.
    """
    handbook = vault_path / "Company_Handbook.md"
    if handbook.exists() and handbook.stat().st_size > 0:
        return False
    if dry_run:
        logging.info("[DRY RUN] Would write %s", handbook)
        return False

    keywords_list = ", ".join(SENSITIVE_KEYWORDS)
    content = f"""# Company Handbook — Rules of Engagement

## Communication Rules
- Always be professional and concise in all communications.
- Never impersonate the user without explicit written approval.
- Do not share personal or financial information with third parties.

## HITL Approval Rules
| Action Category | Auto-Approve Threshold | Always Requires Approval |
|----------------|----------------------|--------------------------|
| File operations | Create, read within vault | Delete, move outside vault |
| Emails | None (Bronze: no sending) | All sends (Silver+) |
| Payments | None (Bronze: no payments) | All payments (Silver+) |
| Social media | None (Bronze: no posting) | All posts (Silver+) |

## Sensitive Keywords
Flag any item containing (case-insensitive): {keywords_list}

When a sensitive keyword is detected:
- Set `hitl_required: true` in the action file frontmatter
- Set `priority: high`
- Route to `/Pending_Approval/` instead of processing automatically

## Dry-Run Mode
- `DRY_RUN=true` during development — no files written outside vault template setup
- Set `DRY_RUN=false` only after verifying vault structure and running end-to-end test

## Oversight Schedule
- Daily: 2-minute dashboard check
- Weekly: 15-minute action log review
- Monthly: Permission boundary and credentials audit
- Quarterly: Full security review
"""
    handbook.write_text(content, encoding="utf-8")
    return True


def main() -> None:
    """CLI entry point: run setup-vault from the command line."""
    import sys
    from dotenv import load_dotenv

    load_dotenv()
    vault_path_str = os.getenv("VAULT_PATH")
    if not vault_path_str:
        print("ERROR: VAULT_PATH environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    dry_run = os.getenv("DRY_RUN", "true").strip().lower() in ("1", "true", "yes")
    vault_path = Path(vault_path_str)

    skill = SetupVaultSkill()
    result = skill.run(vault_path=vault_path, dry_run=dry_run)
    print(f"Setup complete: {result}")


if __name__ == "__main__":
    main()
