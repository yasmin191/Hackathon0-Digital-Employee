"""Abstract base class for all Watcher scripts (Constitution Principle III)."""
import logging
import os
import time
from abc import ABC, abstractmethod
from pathlib import Path


class BaseWatcher(ABC):
    """Base daemon that polls for new events and materialises them as vault action files.

    Subclasses MUST implement:
        check_for_updates() -> list
        create_action_file(item) -> Path
    """

    def __init__(self, vault_path: str, check_interval: int = 60) -> None:
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / "Needs_Action"
        self.check_interval = check_interval
        self.processed_ids: set[str] = set()
        self.logger = logging.getLogger(self.__class__.__name__)

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abstractmethod
    def check_for_updates(self) -> list:
        """Return a list of new items to process since the last check."""

    @abstractmethod
    def create_action_file(self, item) -> Path:
        """Write a .md action file to Needs_Action/ and return its path."""

    # ------------------------------------------------------------------
    # Dry-run support
    # ------------------------------------------------------------------

    @staticmethod
    def is_dry_run() -> bool:
        """Return True if DRY_RUN env var is set to a truthy string."""
        return os.getenv("DRY_RUN", "true").strip().lower() in ("1", "true", "yes")

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Start the polling loop. Runs indefinitely until interrupted."""
        self.logger.info(
            "Starting %s (dry_run=%s, check_interval=%ds)",
            self.__class__.__name__,
            self.is_dry_run(),
            self.check_interval,
        )
        while True:
            try:
                items = self.check_for_updates()
                for item in items:
                    try:
                        self.create_action_file(item)
                    except Exception as exc:  # noqa: BLE001
                        self.logger.error("Failed to create action file for %s: %s", item, exc)
            except Exception as exc:  # noqa: BLE001
                self.logger.error("Error in check_for_updates: %s", exc)
            time.sleep(self.check_interval)
