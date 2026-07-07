"""Node bundle and graph definition for the paperless upload workflow."""

from langgraph.graph import StateGraph, START, END

from src.agent.nodes.paperless.extract import PaperlessExtractNode
from src.agent.nodes.paperless.upload import PaperlessUploadNode

from src.agent.base.bundles import BaseNodeBundle
from src.agent.base.workflow import BaseWorkflow

from src.agent.constants.constants import NodeName

from src.schema.agent.agent_state import PaperlessAgentState
from src.schema.agent.llm_logic import LLMLogicConfig


class PaperlessNodes(BaseNodeBundle):
    """Container for all nodes used by the paperless upload workflow."""

    def __init__(self, default_llm_config: LLMLogicConfig):
        """Build workflow nodes with a shared default LLM configuration."""

        self.extract = PaperlessExtractNode(
            llm_config=default_llm_config,
        )

        self.upload = PaperlessUploadNode()


class PaperlessWorkflow(BaseWorkflow):
    """Build the paperless upload state graph."""

    def __init__(self, nodes: PaperlessNodes):
        """Initialize the workflow with pre-built nodes."""
        self.nodes = nodes

    def build_graph(self) -> StateGraph:
        """Create and wire the paperless upload graph."""
        graph = StateGraph(PaperlessAgentState)

        self.register_nodes(graph=graph, nodes=self.nodes)

        graph.add_edge(START, NodeName.PAPERLESS_EXTRACT)
        graph.add_edge(NodeName.PAPERLESS_EXTRACT, NodeName.PAPERLESS_UPLOAD)
        graph.add_edge(NodeName.PAPERLESS_UPLOAD, END)

        return graph
