"""TriageInboxSkill — reads Needs_Action/, categorises files, updates Dashboard (T019-T020)."""
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

SENSITIVE_KEYWORDS: list[str] = [
    "invoice",
    "payment",
    "urgent",
    "legal",
    "medical",
    "password",
    "credentials",
]

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _parse_frontmatter(text: str) -> dict:
    """Extract YAML frontmatter from a Markdown string.

    Returns a dict of key/value pairs.  Falls back to empty dict on any error.
    """
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        return {}
    frontmatter: dict = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            frontmatter[key.strip()] = value.strip()
    return frontmatter


def _scan_for_keywords(text: str) -> bool:
    """Return True if any sensitive keyword appears in text (case-insensitive)."""
    lowered = text.lower()
    return any(kw in lowered for kw in SENSITIVE_KEYWORDS)


class TriageInboxSkill:
    """Reads all .md files in vault/Needs_Action/ and classifies each one."""

    # ------------------------------------------------------------------
    # T019 — run()
    # ------------------------------------------------------------------

    def run(self, vault_path: Path, dry_run: bool) -> dict:
        """Triage every ActionFile in Needs_Action/ and return a classification dict.

        Returns:
            {filename: {"type": str, "priority": str, "hitl_required": bool}}
        """
        needs_action = vault_path / "Needs_Action"
        needs_action.mkdir(parents=True, exist_ok=True)

        action_files = sorted(needs_action.glob("*.md"))
        results: dict = {}

        logger.info(
            "[triage-inbox] Found %d file(s) in Needs_Action/", len(action_files)
        )

        for action_file in action_files:
            try:
                text = action_file.read_text(encoding="utf-8")
                fm = _parse_frontmatter(text)

                if not fm:
                    logger.warning(
                        "No frontmatter in %s — using defaults", action_file.name
                    )

                item_type = fm.get("type", "unknown")
                priority = fm.get("priority", "medium")
                hitl_required_raw = fm.get("hitl_required", "false")
                hitl_required = hitl_required_raw.lower() in ("true", "yes", "1")

                # Re-run keyword scan to catch any missed flags
                if _scan_for_keywords(action_file.name + "\n" + text):
                    hitl_required = True
                    priority = "high"

                results[action_file.name] = {
                    "type": item_type,
                    "priority": priority,
                    "hitl_required": hitl_required,
                    "path": action_file,
                    "frontmatter": fm,
                }

                self._append_log_entry(
                    vault_path=vault_path,
                    action_type="item_triaged",
                    target=str(action_file),
                    dry_run=dry_run,
                    result="success",
                )
                logger.info(
                    "Triaged %s → priority=%s hitl=%s",
                    action_file.name,
                    priority,
                    hitl_required,
                )
            except Exception as exc:  # noqa: BLE001
                logger.error("Failed to triage %s: %s", action_file.name, exc)
                self._append_log_entry(
                    vault_path=vault_path,
                    action_type="item_triaged",
                    target=str(action_file),
                    dry_run=dry_run,
                    result=f"error: {exc}",
                )

        self._append_log_entry(
            vault_path=vault_path,
            action_type="skill_invoked",
            target=str(needs_action),
            dry_run=dry_run,
            result="success",
        )

        # T020 — update dashboard
        self.update_dashboard(vault_path=vault_path, items=list(results.values()), dry_run=dry_run)

        return results

    # ------------------------------------------------------------------
    # T020 — update_dashboard()
    # ------------------------------------------------------------------

    def update_dashboard(
        self, vault_path: Path, items: list, dry_run: bool
    ) -> None:
        """Rewrite the ## Pending Items table in Dashboard.md with triaged items."""
        dashboard_path = vault_path / "Dashboard.md"
        if not dashboard_path.exists():
            logger.warning("Dashboard.md not found — skipping update")
            return

        if dry_run:
            logger.info(
                "[DRY RUN] Would update Dashboard.md with %d pending item(s)", len(items)
            )
            return

        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")

        # Build new table rows
        if items:
            rows = []
            sorted_items = sorted(
                items, key=lambda x: PRIORITY_ORDER.get(x.get("priority", "medium"), 1)
            )
            for item in sorted_items:
                fm = item.get("frontmatter", {})
                filename = Path(item.get("path", "unknown")).name
                item_type = item.get("type", "unknown")
                priority = item.get("priority", "medium")
                received = fm.get("received", "—")
                rows.append(f"| {filename} | {item_type} | {priority} | {received} |")
            table_body = "\n".join(rows)
        else:
            table_body = "| — | — | — | — |"

        new_table = (
            "## Pending Items\n"
            "| File | Type | Priority | Received |\n"
            "|------|------|----------|----------|\n"
            f"{table_body}"
        )

        text = dashboard_path.read_text(encoding="utf-8")

        # Update frontmatter last_updated
        text = re.sub(
            r"^(last_updated:\s*).*$", f"\\g<1>{now_iso}", text, flags=re.MULTILINE
        )

        # Replace ## Pending Items block
        text = re.sub(
            r"## Pending Items\n.*?(?=\n## |\Z)",
            new_table + "\n",
            text,
            flags=re.DOTALL,
        )

        dashboard_path.write_text(text, encoding="utf-8")
        logger.info("Dashboard.md updated with %d pending item(s)", len(items))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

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
