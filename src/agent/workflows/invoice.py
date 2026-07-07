"""Node bundle and graph definition for invoice generation."""

from langgraph.graph import END, START, StateGraph

from src.agent.base.bundles import BaseNodeBundle
from src.agent.base.workflow import BaseWorkflow
from src.agent.constants.constants import NodeName
from src.agent.nodes.invoice.extract import InvoiceExtractNode
from src.agent.nodes.invoice.generate import InvoiceGenerateNode
from src.schema.agent.agent_state import InvoiceAgentState
from src.schema.agent.llm_logic import LLMLogicConfig


class InvoiceNodes(BaseNodeBundle):
    """Container for all nodes used by invoice generation."""

    def __init__(self, default_llm_config: LLMLogicConfig):
        self.extract = InvoiceExtractNode(llm_config=default_llm_config)
        self.generate = InvoiceGenerateNode()


class InvoiceWorkflow(BaseWorkflow):
    """Build the invoice generation graph."""

    def __init__(self, nodes: InvoiceNodes):
        self.nodes = nodes

    def build_graph(self) -> StateGraph:
        graph = StateGraph(InvoiceAgentState)

        self.register_nodes(graph=graph, nodes=self.nodes)

        graph.add_edge(START, NodeName.INVOICE_EXTRACT)
        graph.add_edge(NodeName.INVOICE_EXTRACT, NodeName.INVOICE_GENERATE)
        graph.add_edge(NodeName.INVOICE_GENERATE, END)

        return graph
