"""Node bundle and graph definition for FinTS transfer execution."""

from langgraph.graph import END, START, StateGraph

from src.agent.base.bundles import BaseNodeBundle
from src.agent.base.workflow import BaseWorkflow
from src.agent.constants.constants import NodeName
from src.agent.nodes.fin.execute import FinTransferExecuteNode
from src.agent.nodes.fin.extract import FinTransferExtractNode
from src.schema.agent.agent_state import FinTransferAgentState
from src.schema.agent.llm_logic import LLMLogicConfig


class FinTransferNodes(BaseNodeBundle):
    """Container for all nodes used by the FinTS transfer workflow."""

    def __init__(self, default_llm_config: LLMLogicConfig):
        self.extract = FinTransferExtractNode(llm_config=default_llm_config)
        self.execute = FinTransferExecuteNode()


class FinTransferWorkflow(BaseWorkflow):
    """Build the FinTS transfer state graph."""

    def __init__(self, nodes: FinTransferNodes):
        self.nodes = nodes

    def build_graph(self) -> StateGraph:
        graph = StateGraph(FinTransferAgentState)

        self.register_nodes(graph=graph, nodes=self.nodes)

        graph.add_edge(START, NodeName.FIN_TRANSFER_EXTRACT)
        graph.add_edge(NodeName.FIN_TRANSFER_EXTRACT, NodeName.FIN_TRANSFER_EXECUTE)
        graph.add_edge(NodeName.FIN_TRANSFER_EXECUTE, END)

        return graph
