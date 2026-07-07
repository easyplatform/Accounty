"""Logger abstractions and event emission helpers."""

from abc import ABC, abstractmethod

from datetime import datetime, timezone

from pydantic import BaseModel

from src.schema.log.event import LogEvent

from src.log.sink import BaseLogSink


class BaseLogger(ABC):
    """Abstract logger interface for structured log events."""

    @abstractmethod
    def log(self, event: LogEvent) -> None:
        """Persist a log event via the configured sink."""
        raise NotImplementedError


class Logger(BaseLogger):
    """Structured logger that writes events through a sink."""

    def __init__(self, sink: BaseLogSink):
        """Initialize logger with a sink implementation."""
        self.sink = sink

    def log(self, event: LogEvent) -> None:
        """Write an already-built event to the sink."""
        self.sink.log(event)

    def emit(
        self,
        *,
        level: str,
        event_type: str,
        message: str,
        component: str | None = None,
        name: str | None = None,
        run_id: str | None = None,
        thread_id: str | None = None,
        correlation_id: str | None = None,
        payload: dict | BaseModel | str | None = None,
        error: str | None = None,
    ) -> None:
        """Build and emit a structured log event.

        Args:
            level: Event level (for example ``INFO`` or ``ERROR``).
            event_type: Event category identifier.
            message: Human-readable message.
            component: Optional component name.
            name: Optional sub-component or node name.
            run_id: Optional run identifier.
            thread_id: Optional thread identifier.
            correlation_id: Optional cross-event correlation identifier.
            payload: Optional event payload dictionary or pydantic model or string.
            error: Optional error text.
        """
        if isinstance(payload, BaseModel):
            payload = payload.model_dump()

        if isinstance(payload, str):
            payload = {"payload": payload}

        event = LogEvent(
            timestamp=datetime.now(timezone.utc),
            level=level,
            event_type=event_type,
            message=message,
            component=component,
            name=name,
            run_id=run_id,
            thread_id=thread_id,
            correlation_id=correlation_id,
            payload=payload or {},
            error=error,
        )
        self.sink.log(event=event)
