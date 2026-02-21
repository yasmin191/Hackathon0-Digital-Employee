"""NDJSON structured logging for the vault (Constitution Principle V)."""
import json
import logging
from datetime import date, datetime, timezone
from pathlib import Path


class NDJSONHandler(logging.Handler):
    """Append one JSON object per line to vault/Logs/YYYY-MM-DD.json.

    Each emitted record is written as a single line of valid JSON
    (newline-delimited JSON / NDJSON format). The log file is created
    if absent and lines are appended — the file is never overwritten.

    Required LogRecord extra fields (pass via logger.info(..., extra={...})):
        action_type, actor, target, parameters, approval_status, approved_by
    """

    def __init__(self, log_dir: Path) -> None:
        super().__init__()
        self.log_dir = Path(log_dir)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            log_path = self.log_dir / f"{date.today().isoformat()}.json"
            entry = {
                "timestamp": datetime.now(tz=timezone.utc).isoformat(),
                "action_type": getattr(record, "action_type", record.levelname.lower()),
                "actor": getattr(record, "actor", "system"),
                "target": getattr(record, "target", None),
                "parameters": getattr(record, "parameters", {}),
                "approval_status": getattr(record, "approval_status", "not_required"),
                "approved_by": getattr(record, "approved_by", None),
                "result": self.format(record),
            }
            with open(log_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry) + "\n")
        except Exception:  # noqa: BLE001
            self.handleError(record)


def get_vault_logger(log_dir: Path, name: str = "vault") -> logging.Logger:
    """Return a logger that writes NDJSON to vault/Logs/ and text to console.

    Parameters
    ----------
    log_dir : Path
        Directory where YYYY-MM-DD.json log files are written.
    name : str
        Logger name (used to namespace the logger).
    """
    vault_logger = logging.getLogger(name)
    if vault_logger.handlers:
        return vault_logger

    vault_logger.setLevel(logging.DEBUG)

    # NDJSON file handler
    ndjson_handler = NDJSONHandler(log_dir)
    ndjson_handler.setFormatter(logging.Formatter("%(message)s"))
    vault_logger.addHandler(ndjson_handler)

    # Console handler for human-readable output
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    vault_logger.addHandler(console_handler)

    return vault_logger
