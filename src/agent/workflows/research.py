"""Node bundle and graph definition for the project workflow."""

from langgraph.graph import StateGraph, START, END

from src.agent.nodes.search.research_planner import ResearchPlannerNode
from src.agent.nodes.search.research_execution import ResearchExeNode

from src.agent.base.bundles import BaseNodeBundle
from src.agent.base.workflow import BaseWorkflow

from src.agent.constants.constants import NodeName

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig


class ResearchNodes(BaseNodeBundle):
    """Container for all nodes used by the project workflow."""

    def __init__(self, default_llm_config: LLMLogicConfig):
        """Build workflow nodes with a shared default LLM configuration."""

        self.plan = ResearchPlannerNode(
            llm_config=default_llm_config,
        )

        self.exec = ResearchExeNode(
            llm_config=default_llm_config,
        )


class ResearchWorkflow(BaseWorkflow):
    """Build the project state graph."""

    def __init__(self, nodes: ResearchNodes):
        """Initialize the workflow with pre-built nodes."""
        self.nodes = nodes

    def build_graph(self) -> StateGraph:
        """Create and wire the project graph."""
        graph = StateGraph(AgentState)

        self.register_nodes(graph=graph, nodes=self.nodes)

        graph.add_edge(START, NodeName.RESEARCH_PLANNER)
        graph.add_edge(NodeName.RESEARCH_PLANNER, NodeName.RESEARCH_EXE)
        graph.add_edge(NodeName.RESEARCH_EXE, END)

        return graph
