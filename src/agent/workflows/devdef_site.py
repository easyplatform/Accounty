"""Node bundle and graph definition for the site devdef workflow."""

from langgraph.graph import StateGraph, START, END

from src.agent.nodes.oncall.devdef_site import DevDeSiteNode
from src.agent.nodes.oncall.final import FinalNode

from src.agent.base.bundles import BaseNodeBundle
from src.agent.base.workflow import BaseWorkflow

from src.agent.constants.constants import NodeName

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig


class DevDefNodes(BaseNodeBundle):
    """Container for all nodes used by the site devdef workflow."""

    def __init__(self, default_llm_config: LLMLogicConfig):
        """Build workflow nodes with a shared default LLM configuration."""

        self.devdef_logic = DevDeSiteNode(
            llm_config=default_llm_config,
        )
        self.final = FinalNode()


class DevDefWorkflow(BaseWorkflow):
    """Build the site devdef state graph."""

    def __init__(self, nodes: DevDefNodes):
        """Initialize the workflow with pre-built nodes."""
        self.nodes = nodes

    def build_graph(self) -> StateGraph:
        """Create and wire the site devdef graph."""
        graph = StateGraph(AgentState)

        self.register_nodes(graph=graph, nodes=self.nodes)

        graph.add_edge(START, NodeName.DEFDEV_ALLSITE)
        graph.add_edge(NodeName.FINAL, END)

        return graph
