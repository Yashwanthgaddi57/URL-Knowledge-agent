"""Logging configuration for the backend application."""

import logging
import sys
from typing import Optional
from datetime import datetime


class StructuredFormatter(logging.Formatter):
    """Custom formatter that adds structured fields."""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.utcfromtimestamp(record.created).isoformat() + "Z"
        log_entry = {
            "timestamp": timestamp,
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "url"):
            log_entry["url"] = record.url
        if hasattr(record, "processing_time"):
            log_entry["processing_time"] = record.processing_time
        if hasattr(record, "chunks_count"):
            log_entry["chunks_count"] = record.chunks_count
        if hasattr(record, "error"):
            log_entry["error"] = record.error
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = self.formatException(record.exc_info)

        # Simple readable format for console
        parts = [f"[{timestamp}]", f"{record.levelname:8s}", record.getMessage()]
        if hasattr(record, "url"):
            parts.append(f"(url={record.url})")
        if hasattr(record, "processing_time"):
            parts.append(f"({record.processing_time})")
        return " ".join(parts)


def setup_logging(level: str = "INFO") -> None:
    """Setup logging configuration."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(StructuredFormatter())

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    # Remove any existing handlers
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Set third-party loggers to WARNING to reduce noise
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the given name."""
    return logging.getLogger(name)
