"""Schema models for structured logging payloads."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class LogEvent(BaseModel):
    """Structured log event emitted by application components."""

    timestamp: datetime
    level: str
    event_type: str
    message: str

    component: str | None = None
    name: str | None = None

    run_id: str | None = None
    thread_id: str | None = None
    correlation_id: str | None = None

    payload: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class NodeLogPayload(BaseModel):
    """Minimal payload for node-scoped log events."""

    node_name: str
    task_name: str | None = None


class LLMLogPayload(BaseModel):
    """Payload for LLM invocation telemetry."""

    provider: str
    model: str
    prompt_name: str | None = None
    latency_ms: int | None = None
    token_input: int | None = None
    token_output: int | None = None
