import json
import logging
import logging.handlers
import os
import re
from datetime import datetime
from pathlib import Path

LOGS_DIR = Path(__file__).resolve().parent.parent.parent / "logs"


def mask_email(value: str) -> str:
    if "@" in value:
        local, domain = value.rsplit("@", 1)
        return f"{local[0]}***@{domain}"
    return value


def mask_phone(value: str) -> str:
    cleaned = re.sub(r"\D", "", value)
    if len(cleaned) >= 4:
        return cleaned[:2] + "****" + cleaned[-2:]
    return value


class PiiFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        for key in ("email", "phone"):
            val = getattr(record, key, None)
            if val:
                mask_fn = mask_email if key == "email" else mask_phone
                msg = msg.replace(val, mask_fn(val))
        return msg


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "ts": datetime.utcfromtimestamp(record.created).isoformat() + "Z",
            "level": record.levelname,
            "name": record.name,
            "message": record.getMessage(),
        }
        for key in ("request_id", "method", "path", "status", "duration_ms", "ip", "email", "phone"):
            val = getattr(record, key, None)
            if val:
                if key in ("email", "phone"):
                    mask_fn = mask_email if key == "email" else mask_phone
                    val = mask_fn(val)
                log_entry[key] = val
        return json.dumps(log_entry, ensure_ascii=False)


def setup_logger(name: str = "app") -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    os.makedirs(LOGS_DIR, exist_ok=True)

    app_handler = logging.handlers.RotatingFileHandler(
        LOGS_DIR / "app.log", maxBytes=10_485_760, backupCount=5, encoding="utf-8"
    )
    app_handler.setLevel(logging.INFO)
    app_handler.setFormatter(JsonFormatter())

    error_handler = logging.handlers.RotatingFileHandler(
        LOGS_DIR / "error.log", maxBytes=10_485_760, backupCount=5, encoding="utf-8"
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(JsonFormatter())

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(PiiFormatter("%(asctime)s %(levelname)s %(message)s"))

    logger.addHandler(app_handler)
    logger.addHandler(error_handler)
    logger.addHandler(console_handler)

    return logger


logger = setup_logger()
