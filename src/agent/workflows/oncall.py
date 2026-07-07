"""Node bundle and graph definition for the on-call workflow."""

from langgraph.graph import StateGraph, START, END

from src.agent.nodes.oncall.code import CodeNode
from src.agent.nodes.oncall.devdef import DevDefNode
from src.agent.nodes.oncall.final import FinalNode

from src.agent.base.bundles import BaseNodeBundle
from src.agent.base.workflow import BaseWorkflow

from src.agent.constants.constants import NodeName

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig


class OnCallNodes(BaseNodeBundle):
    """Container for all nodes used by the on-call workflow."""

    def __init__(self, default_llm_config: LLMLogicConfig):
        """Build workflow nodes with a shared default LLM configuration."""

        self.devdef_logic = DevDefNode(
            llm_config=default_llm_config,
        )
        self.code = CodeNode(
            llm_config=default_llm_config,
        )
        self.final = FinalNode()


class OnCallWorkflow(BaseWorkflow):
    """Build the on-call state graph."""

    def __init__(self, nodes: OnCallNodes):
        """Initialize the workflow with pre-built nodes."""
        self.nodes = nodes

    def build_graph(self) -> StateGraph:
        """Create and wire the on-call graph."""
        graph = StateGraph(AgentState)

        self.register_nodes(graph=graph, nodes=self.nodes)

        graph.add_edge(START, NodeName.DEFDEV)
        graph.add_edge(NodeName.FINAL, END)

        return graph
