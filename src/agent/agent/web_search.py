"""Project agent assembly and execution entrypoint."""

from src.agent.base.agent import AbstractAgent
from src.agent.workflows.websearch import WebSearchNodes, WebSearchtWorkflow

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.output.output import Answer

class WebSearchAgent(AbstractAgent[AgentState]):
    """Construct and run the project workflow."""

    def __init__(self, llm_config: LLMLogicConfig | None = None):
        """Initialize the agent and compile its workflow.

        Args:
            llm_config: Optional override for provider and model settings.
        """

        llm_config = llm_config

        if not llm_config:
            llm_config = LLMLogicConfig()

        nodes = WebSearchNodes(default_llm_config=llm_config)
        workflow = WebSearchtWorkflow(nodes=nodes)
        self.app = workflow.compile()

    def run(self, state: AgentState) -> AgentState:
        """Invoke the compiled workflow with the given state.

        Args:
            state: Initial state for the graph invocation.

        Returns:
            Resulting state dictionary returned by LangGraph.
        """

        result = self.app.invoke(state)

        return AgentState.model_validate(result)
    
    def format_result(self, final_state) -> Answer:
        return Answer(answer=final_state.result)
