"""Workflow abstractions for building and compiling state graphs."""

from __future__ import annotations

from abc import ABC, abstractmethod

from langgraph.graph import StateGraph

from src.agent.base.bundles import BaseNodeBundle


class BaseWorkflow(ABC):
    """Base class for workflows backed by a ``StateGraph``."""

    def register_nodes(self, graph: StateGraph, nodes: BaseNodeBundle) -> None:
        """Register all bundled nodes into a graph.

        Args:
            graph: Graph instance to mutate.
            nodes: Bundle providing named node callables.
        """
        for name, node in nodes.as_dict().items():
            graph.add_node(name, node)

    @abstractmethod
    def build_graph(self) -> StateGraph:
        """Build and return the workflow graph."""
        raise NotImplementedError

    def compile(self):
        """Compile the workflow graph using LangGraph defaults.

        Returns:
            The compiled graph object produced by ``StateGraph.compile``.
        """
        return self.build_graph().compile()
