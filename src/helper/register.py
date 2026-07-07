from __future__ import annotations

import os

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    def load_dotenv():
        return False

from src.log.log import Logger
from src.log.sink import BaseLogSink, TextFileLogSink

_global_logger: Logger | None = None
_global_config: dict[str, str] | None = None
_DEFAULT_LOG_FILE = "agent.log.jsonl"


def configure_logger(sink: BaseLogSink | None = None) -> Logger:
    global _global_logger
    _global_logger = Logger(sink or TextFileLogSink(_DEFAULT_LOG_FILE))
    return _global_logger


def get_logger() -> Logger:
    global _global_logger
    if _global_logger is None:
        return configure_logger()
    return _global_logger


def register_logger():
    configure_logger(sink=TextFileLogSink(_DEFAULT_LOG_FILE))


def register_config():
    """Load environment variables from .env and cache them as a dict."""
    global _global_config

    load_dotenv()
    _global_config = dict(os.environ)


def get_required_config_value(key: str) -> str:
    """Return a required config value or raise a clear exception."""
    if not _global_config:
        raise RuntimeError(f"The global config is not set.")

    if key not in _global_config:
        raise KeyError(f"The {key} is not available in the global config.")

    return _global_config[key]


def get_config_value(key: str) -> str | None:
    """Return a required config value or return None in case not present."""
    if not _global_config:
        raise RuntimeError(f"The global config is not set.")

    result = None

    if key in _global_config:
        result = _global_config[key]

    return result


def register():
    register_config()
    register_logger()
