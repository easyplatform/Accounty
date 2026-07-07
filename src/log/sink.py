"""Log sink implementations for console and rotating file output."""

from abc import ABC, abstractmethod
import json
import logging
from logging.handlers import RotatingFileHandler
import sys

from src.schema.log.event import LogEvent


class BaseLogSink(ABC):
    """Abstract sink interface for structured log events."""

    @abstractmethod
    def log(self, event: LogEvent) -> None:
        """Write one structured event to the sink destination."""
        raise NotImplementedError

    @staticmethod
    def to_logging_level(level: str) -> int:
        """Map textual level names to ``logging`` constants."""
        mapping = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL,
        }
        return mapping.get(level.upper(), logging.INFO)


class ConsoleLogSink(BaseLogSink):
    """Write JSON-serialized events to stdout via ``logging``."""

    def __init__(self, logger_name: str = "agent.console", logger_level=logging.DEBUG):
        """Initialize or reuse a stdout-backed logger."""
        self._logger = logging.getLogger(logger_name)
        self._logger.setLevel(logger_level)
        self._logger.propagate = False

        if not self._logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            handler.setLevel(logger_level)
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)

    def log(self, event: LogEvent) -> None:
        """Serialize and emit one event on the configured logger."""
        self._logger.log(
            self.to_logging_level(event.level),
            json.dumps(event.model_dump(mode="json"), ensure_ascii=False),
        )


class TextFileLogSink(BaseLogSink):
    """Write JSON-serialized events to a rotating text file."""

    def __init__(
        self,
        filepath: str,
        logger_name: str = "agent.file",
        logger_level=logging.WARNING,
        max_bytes: int = 10_000_000,
        backup_count: int = 5,
    ):
        """Initialize or reuse a rotating file logger."""
        self._logger = logging.getLogger(logger_name)
        self._logger.setLevel(logger_level)
        self._logger.propagate = False

        if not self._logger.handlers:
            handler = RotatingFileHandler(
                filepath,
                maxBytes=max_bytes,
                backupCount=backup_count,
                encoding="utf-8",
            )
            handler.setLevel(logger_level)
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)

    def log(self, event: LogEvent) -> None:
        """Serialize and emit one event on the configured file logger."""
        self._logger.log(
            self.to_logging_level(event.level),
            json.dumps(event.model_dump(mode="json"), ensure_ascii=False),
        )
