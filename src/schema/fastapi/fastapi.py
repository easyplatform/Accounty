from __future__ import annotations

from datetime import datetime
from typing import Any, Type
from datetime import datetime, UTC

from pydantic import BaseModel, Field, ConfigDict

from src.agent.base.agent import AbstractAgent
from src.schema.agent.agent_state import AgentStateBase

class AgentResult(BaseModel):
    name: str
    success: bool
    date: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] | None = None
    error: str | None = None


class AgentDefinition(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str
    agent_class: Type[AbstractAgent]
    state_class: Type[AgentStateBase]

class AgentRequest(BaseModel):
    input: dict[str, Any]

