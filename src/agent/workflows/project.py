"""Node bundle and graph definition for the project workflow."""

from langgraph.graph import StateGraph, START, END

from src.agent.nodes.project.requirements_node import RequirementsNode
from src.agent.nodes.project.implementation_plan_node import ImplementationPlanNode
from src.agent.nodes.project.implementation_task_node import ImplementationTaskNode

from src.agent.base.bundles import BaseNodeBundle
from src.agent.base.workflow import BaseWorkflow

from src.agent.constants.constants import NodeName

from src.schema.agent.agent_state import ProjectAgentState
from src.schema.agent.llm_logic import LLMLogicConfig


class ProjectNodes(BaseNodeBundle):
    """Container for all nodes used by the project workflow."""

    def __init__(self, default_llm_config: LLMLogicConfig):
        """Build workflow nodes with a shared default LLM configuration."""

        self.requriements = RequirementsNode(
            llm_config=default_llm_config,
        )
        self.implementation_plan = ImplementationPlanNode(
            llm_config=default_llm_config,
        )
        self.implementation_task = ImplementationTaskNode(
            llm_config=default_llm_config,
        )

class ProjectWorkflow(BaseWorkflow):
    """Build the project state graph."""

    def __init__(self, nodes: ProjectNodes):
        """Initialize the workflow with pre-built nodes."""
        self.nodes = nodes

    def build_graph(self) -> StateGraph:
        """Create and wire the project graph."""
        graph = StateGraph(ProjectAgentState)

        self.register_nodes(graph=graph, nodes=self.nodes)

        graph.add_edge(START, NodeName.REQU)
        graph.add_edge(NodeName.REQU, NodeName.IMPLEMENTATION_PLAN)
        graph.add_edge(NodeName.IMPLEMENTATION_PLAN, NodeName.IMPLEMENTATION_TASK)
        graph.add_edge(NodeName.IMPLEMENTATION_TASK, END)

        return graph
