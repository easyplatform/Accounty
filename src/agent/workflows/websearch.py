"""Node bundle and graph definition for the project workflow."""

from langgraph.graph import StateGraph, START, END

from src.agent.nodes.search.web_search import WebResearchNode
from src.agent.nodes.search.web_download import WebDownloadNode
from src.agent.nodes.search.final import WebSearchFinalNode
from src.agent.nodes.search.brain import BrainNode

from src.agent.base.bundles import BaseNodeBundle
from src.agent.base.workflow import BaseWorkflow

from src.agent.constants.constants import NodeName

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig


class WebSearchNodes(BaseNodeBundle):
    """Container for all nodes used by the project workflow."""

    def __init__(self, default_llm_config: LLMLogicConfig):
        """Build workflow nodes with a shared default LLM configuration."""

        self.web = WebResearchNode(
            llm_config=default_llm_config,
        )

        self.download = WebDownloadNode()

        self.final = WebSearchFinalNode(
            llm_config=default_llm_config,
        )

        self.brain = BrainNode(
            llm_config=default_llm_config,
        )


class WebSearchtWorkflow(BaseWorkflow):
    """Build the project state graph."""

    def __init__(self, nodes: WebSearchNodes):
        """Initialize the workflow with pre-built nodes."""
        self.nodes = nodes

    def build_graph(self) -> StateGraph:
        """Create and wire the project graph."""
        graph = StateGraph(AgentState)

        self.register_nodes(graph=graph, nodes=self.nodes)

        graph.add_edge(START, NodeName.WEB)
        graph.add_edge(NodeName.WEB, NodeName.WEB_DOWNLOAD)
        graph.add_edge(NodeName.WEB_DOWNLOAD, NodeName.FINAL)
        graph.add_edge(NodeName.FINAL, NodeName.BRAIN)
        graph.add_edge(NodeName.BRAIN, END)

        return graph
