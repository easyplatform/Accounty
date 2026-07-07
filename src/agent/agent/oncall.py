"""On-call agent assembly and execution entrypoint."""

from src.agent.base.agent import AbstractAgent
from src.agent.workflows.oncall import OnCallWorkflow, OnCallNodes

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.LLM.connector.constants import ConnectorType


class OnCallAgent(AbstractAgent[AgentState]):
    """Construct and run the on-call analysis workflow."""

    def __init__(self, llm_config: LLMLogicConfig | None = None):
        """Initialize the agent and compile its workflow.

        Args:
            llm_config: Optional override for provider and model settings.
        """

        self.llm_config = llm_config

        if not llm_config:
            # init default llm config from .env file
            self.llm_config = LLMLogicConfig()

        nodes = OnCallNodes(default_llm_config=self.llm_config)
        workflow = OnCallWorkflow(nodes=nodes)
        self.app = workflow.compile()

    def run(self, state: AgentState) -> AgentState:
        """Invoke the compiled workflow with the given state.

        Args:
            state: Initial state for the graph invocation.

        Returns:
            Resulting state dictionary returned by LangGraph.
        """

        result = self.app.invoke(state)

        AgentState(**result)

        return result
