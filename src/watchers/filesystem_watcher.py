"""FileSystemWatcher — monitors vault/Inbox/ for new files via watchdog (T014-T017)."""
import json
import logging
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Pakistan Standard Time = UTC+5
LOCAL_TZ = timezone(timedelta(hours=5))

from dotenv import load_dotenv
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from src.watchers.base_watcher import BaseWatcher

SENSITIVE_KEYWORDS: list[str] = [
    "invoice",
    "payment",
    "urgent",
    "legal",
    "medical",
    "password",
    "credentials",
]


class _InboxEventHandler(FileSystemEventHandler):
    """Watchdog event handler that queues created file paths."""

    def __init__(self, queue: list[Path]) -> None:
        super().__init__()
        self._queue = queue

    def on_created(self, event) -> None:  # noqa: ANN001
        if not event.is_directory:
            self._queue.append(Path(event.src_path))


class FileSystemWatcher(BaseWatcher):
    """Watches a vault Inbox folder for new files and materialises ActionFiles.

    Subclass of BaseWatcher that uses watchdog's Observer (OS-native events)
    instead of a polling loop.
    """

    def __init__(self, vault_path: str, watch_folder: str | None = None) -> None:
        super().__init__(vault_path)
        self.watch_folder: Path = (
            Path(watch_folder)
            if watch_folder
            else self.vault_path / "Inbox"
        )
        self.watch_folder.mkdir(parents=True, exist_ok=True)
        self._event_queue: list[Path] = []
        self._observer: Observer | None = None

    # ------------------------------------------------------------------
    # T014 — check_for_updates
    # ------------------------------------------------------------------

    def check_for_updates(self) -> list[Path]:
        """Return new file paths queued since the last call (deduplicates via processed_ids)."""
        new_items: list[Path] = []
        while self._event_queue:
            path = self._event_queue.pop(0)
            key = str(path)
            if key not in self.processed_ids:
                self.processed_ids.add(key)
                new_items.append(path)
        return new_items

    # ------------------------------------------------------------------
    # T015 — create_action_file
    # ------------------------------------------------------------------

    def create_action_file(self, item: Path) -> Path:  # type: ignore[override]
        """Write an ActionFile to Needs_Action/ for the given inbox file path.

        If DRY_RUN is active, logs the intended action and returns early.
        Also reads item content to perform sensitive keyword detection (T016).
        """
        received = datetime.now(LOCAL_TZ).isoformat(timespec="seconds")
        slug = item.stem
        ts = datetime.now(LOCAL_TZ).strftime("%Y%m%d-%H%M%S")
        action_id = f"FILE_{slug}_{ts}"

        priority = "medium"
        hitl_required = False

        # ------------------------------------------------------------------
        # T016 — sensitive keyword detection
        # ------------------------------------------------------------------
        content_to_scan = item.name.lower()
        try:
            if item.exists() and item.stat().st_size < 1_000_000:  # skip files > 1 MB
                content_to_scan += "\n" + item.read_text(errors="replace").lower()
        except OSError:
            pass  # Cannot read file content — scan filename only

        for keyword in SENSITIVE_KEYWORDS:
            if keyword in content_to_scan:
                hitl_required = True
                priority = "high"
                self.logger.info(
                    "Sensitive keyword '%s' detected in '%s' — setting hitl_required=true",
                    keyword,
                    item.name,
                )
                break

        target_path = self.needs_action / f"{action_id}.md"

        if self.is_dry_run():
            self.logger.info("[DRY RUN] Would create %s", target_path)
            self._append_log_entry(
                action_id=action_id,
                action_type="action_created",
                target=str(target_path),
                dry_run=True,
                result="dry_run",
            )
            return target_path

        frontmatter = (
            "---\n"
            f"id: {action_id}\n"
            "type: file_drop\n"
            f"source: {item.name}\n"
            f"received: {received}\n"
            f"priority: {priority}\n"
            "status: pending\n"
            f"hitl_required: {str(hitl_required).lower()}\n"
            "actor: watcher\n"
            "---\n"
        )
        if hitl_required:
            approval_section = (
                "## ⚠️ Sensitive File — Human Approval Required\n\n"
                "> This file contains a sensitive keyword. Review carefully before approving.\n\n"
                "- [ ] Reviewed\n"
                "- [ ] Approve\n"
                "- [ ] Reject\n"
            )
        else:
            approval_section = (
                "## Approval\n\n"
                "- [ ] Approve\n"
            )

        body = (
            "\n"
            "## Summary\n\n"
            f"New file detected in Inbox: `{item.name}`\n\n"
            "## Suggested Actions\n\n"
            "- [ ] Review the file content\n"
            "- [ ] Determine if further processing is required\n\n"
            + approval_section
        )

        self.needs_action.mkdir(parents=True, exist_ok=True)
        target_path.write_text(frontmatter + body, encoding="utf-8")
        self.logger.info("Created ActionFile: %s", target_path.name)

        self._append_log_entry(
            action_id=action_id,
            action_type="action_created",
            target=str(target_path),
            dry_run=False,
            result="success",
        )
        return target_path

    # ------------------------------------------------------------------
    # Approval polling — check Needs_Action/ for approved files
    # ------------------------------------------------------------------

    def check_approvals(self) -> None:
        """Scan Needs_Action/ for files where Approve or Reject is checked.

        Normal file:
          - [x] Approve → Done/
        Sensitive file (hitl_required: true):
          - [x] Approve → Approved/
          - [x] Reject  → Rejected/
        """
        done_dir = self.vault_path / "Done"
        approved_dir = self.vault_path / "Approved"
        rejected_dir = self.vault_path / "Rejected"
        done_dir.mkdir(parents=True, exist_ok=True)
        approved_dir.mkdir(parents=True, exist_ok=True)
        rejected_dir.mkdir(parents=True, exist_ok=True)

        for action_file in self.needs_action.glob("*.md"):
            if action_file.name == ".gitkeep":
                continue
            try:
                content = action_file.read_text(encoding="utf-8")
            except OSError:
                continue

            is_sensitive = "hitl_required: true" in content

            if "- [x] Approve" in content:
                if is_sensitive:
                    dest = approved_dir / action_file.name
                    new_status = "status: approved"
                    log_action = "item_approved"
                    log_msg = "Approved (sensitive) — moved to Approved/"
                else:
                    dest = done_dir / action_file.name
                    new_status = "status: done"
                    log_action = "item_done"
                    log_msg = "Approved — moved to Done/"

                updated = content.replace("status: pending", new_status)
                dest.write_text(updated, encoding="utf-8")
                action_file.unlink()
                self.logger.info("%s: %s", log_msg, action_file.name)
                self._append_log_entry(
                    action_id=action_file.stem,
                    action_type=log_action,
                    target=str(dest),
                    dry_run=False,
                    result="success",
                )

            elif "- [x] Reject" in content:
                updated = content.replace("status: pending", "status: rejected")
                dest = rejected_dir / action_file.name
                dest.write_text(updated, encoding="utf-8")
                action_file.unlink()
                self.logger.info("Rejected — moved to Rejected/: %s", action_file.name)
                self._append_log_entry(
                    action_id=action_file.stem,
                    action_type="item_rejected",
                    target=str(dest),
                    dry_run=False,
                    result="rejected",
                )

    # ------------------------------------------------------------------
    # Dashboard auto-update
    # ------------------------------------------------------------------

    def update_dashboard(self) -> None:
        """Rewrite Dashboard.md with current vault counts and activity."""
        dashboard = self.vault_path / "Dashboard.md"
        now = datetime.now(LOCAL_TZ).isoformat(timespec="seconds")

        # Count files in each folder
        pending = len([f for f in self.needs_action.glob("*.md") if f.name != ".gitkeep"])
        approved_dir = self.vault_path / "Approved"
        awaiting = len([f for f in approved_dir.glob("*.md") if f.name != ".gitkeep"]) if approved_dir.exists() else 0

        # Read existing activity lines
        activity_lines = []
        if dashboard.exists():
            lines = dashboard.read_text(encoding="utf-8").splitlines()
            in_activity = False
            for line in lines:
                if line.startswith("## Recent Activity"):
                    in_activity = True
                    continue
                if in_activity and line.startswith("## "):
                    break
                if in_activity and line.startswith("- "):
                    activity_lines.append(line)

        # Add new entry at top, keep last 10
        activity_lines = [f"- Watcher updated at {now}"] + activity_lines
        activity_lines = activity_lines[:10]
        activity_block = "\n".join(activity_lines)

        content = f"""---
last_updated: {now}
actor: watcher
---

# AI Employee Dashboard

## Status
- **Watcher**: Running (dry_run={str(self.is_dry_run()).lower()})
- **Pending Items**: {pending}
- **Awaiting Approval**: {awaiting}

## Pending Items
| File | Type | Priority | Received |
|------|------|----------|----------|
"""
        # Add pending items to table
        pending_rows = []
        for f in self.needs_action.glob("*.md"):
            if f.name == ".gitkeep":
                continue
            try:
                text = f.read_text(encoding="utf-8")
                ftype = "file_drop"
                priority = "medium"
                received = "—"
                for line in text.splitlines():
                    if line.startswith("type:"):
                        ftype = line.split(":", 1)[1].strip()
                    if line.startswith("priority:"):
                        priority = line.split(":", 1)[1].strip()
                    if line.startswith("received:"):
                        received = line.split(":", 1)[1].strip()
                pending_rows.append(f"| {f.name} | {ftype} | {priority} | {received} |")
            except OSError:
                pass

        if pending_rows:
            content += "\n".join(pending_rows) + "\n"
        else:
            content += "| — | — | — | — |\n"

        content += f"""
## Recent Activity
{activity_block}

## Active Alerts
- None
"""
        dashboard.write_text(content, encoding="utf-8")
        self.logger.info("Dashboard updated.")

    # ------------------------------------------------------------------
    # T017 — run() override using watchdog Observer
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Start the watchdog Observer and block until interrupted."""
        import time
        self.logger.info(
            "Starting FileSystemWatcher on %s (dry_run=%s)",
            self.watch_folder,
            self.is_dry_run(),
        )
        handler = _InboxEventHandler(self._event_queue)
        self._observer = Observer()
        self._observer.schedule(handler, str(self.watch_folder), recursive=False)
        self._observer.start()
        self.logger.info("Observer started. Watching %s …", self.watch_folder)
        try:
            while True:
                items = self.check_for_updates()
                for item in items:
                    try:
                        self.create_action_file(item)
                    except Exception as exc:  # noqa: BLE001
                        self.logger.error("Failed to process %s: %s", item, exc)
                self.check_approvals()
                self.update_dashboard()
                time.sleep(5)
        except KeyboardInterrupt:
            self.logger.info("Interrupted — stopping observer.")
        finally:
            if self._observer and self._observer.is_alive():
                self._observer.stop()
                self._observer.join()
            self.logger.info("FileSystemWatcher stopped.")

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _append_log_entry(
        self,
        *,
        action_id: str,
        action_type: str,
        target: str,
        dry_run: bool,
        result: str,
    ) -> None:
        """Append a NDJSON log entry to vault/Logs/YYYY-MM-DD.json."""
        log_dir = self.vault_path / "Logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / f"{datetime.now(LOCAL_TZ).date().isoformat()}.json"
        entry = {
            "timestamp": datetime.now(LOCAL_TZ).isoformat(timespec="seconds"),
            "action_type": action_type,
            "actor": "watcher",
            "target": target,
            "parameters": {"action_id": action_id, "dry_run": dry_run},
            "approval_status": "not_required",
            "approved_by": None,
            "result": result,
        }
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")


# ------------------------------------------------------------------
# T017 — PM2 / CLI entry point
# ------------------------------------------------------------------

if __name__ == "__main__":
    load_dotenv()

    vault_path_str = os.getenv("VAULT_PATH", "").strip()
    if not vault_path_str:
        print("ERROR: VAULT_PATH is not configured. Set it in your .env file.")
        raise SystemExit(1)

    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    watch_folder_str = os.getenv("WATCH_FOLDER", "").strip() or None

    watcher = FileSystemWatcher(vault_path=vault_path_str, watch_folder=watch_folder_str)
    watcher.run()
