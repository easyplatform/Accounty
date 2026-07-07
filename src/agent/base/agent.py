"""Base abstractions for executable agents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from src.schema.agent.agent_state import AgentStateBase

StateT = TypeVar("StateT", bound=AgentStateBase)


class AbstractAgent(ABC, Generic[StateT]):
    """Abstract base class for agents that execute from a state object."""

    def format_result(self, final_state: StateT):
        return final_state
    
    @abstractmethod
    def run(self, state: StateT) -> StateT:
        """Run the agent and return the resulting state."""
        raise NotImplementedError
