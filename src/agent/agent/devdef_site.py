"""Site devdef agent assembly and execution entrypoint."""

from src.agent.base.agent import AbstractAgent
from src.agent.workflows.devdef_site import DevDefWorkflow, DevDefNodes

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig


class DevDefAgent(AbstractAgent[AgentState]):
    """Construct and run the site devdef workflow."""

    def __init__(self, llm_config: LLMLogicConfig | None = None):
        """Initialize the agent and compile its workflow.

        Args:
            llm_config: Optional override for provider and model settings.
        """

        llm_config = llm_config

        if not llm_config:
            llm_config = LLMLogicConfig()

        nodes = DevDefNodes(default_llm_config=llm_config)
        workflow = DevDefWorkflow(nodes=nodes)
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
