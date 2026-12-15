
import json
import logging

from pathlib import Path
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler


BASE_DIR = Path(__file__).resolve().parent.parent

LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / "audit.log"

logger = logging.getLogger("querymind.audit")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:

    handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )

    handler.setFormatter(
        logging.Formatter("%(message)s")
    )

    logger.addHandler(handler)


class AuditLogger:

    def log_event(
        self,
        request_id: str,
        username: str,
        role: str,
        status: str,
        tables: list[str] | None = None,
        row_count: int = 0,
        attempts: int = 0,
        metrics: dict | None = None
    ):

        event = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "request_id": request_id,
            "username": username,
            "role": role,
            "status": status,
            "tables": tables or [],
            "row_count": row_count,
            "attempts": attempts,
            "metrics": metrics or {}
        }

        logger.info(json.dumps(event, default=str))
