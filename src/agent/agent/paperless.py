"""Paperless agent assembly and execution entrypoint."""

from src.agent.base.agent import AbstractAgent
from src.agent.workflows.paperless import PaperlessNodes, PaperlessWorkflow

from src.schema.agent.agent_state import PaperlessAgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.output.output import Answer


class PaperlessAgent(AbstractAgent[PaperlessAgentState]):
    """Construct and run the paperless upload workflow."""

    def __init__(self, llm_config: LLMLogicConfig | None = None):
        """Initialize the agent and compile its workflow.

        Args:
            llm_config: Optional override for provider and model settings.
        """

        llm_config = llm_config

        if not llm_config:
            llm_config = LLMLogicConfig()

        nodes = PaperlessNodes(default_llm_config=llm_config)
        workflow = PaperlessWorkflow(nodes=nodes)
        self.app = workflow.compile()

    def run(self, state: PaperlessAgentState) -> PaperlessAgentState:
        """Invoke the compiled workflow with the given state.

        Args:
            state: Initial state for the graph invocation.

        Returns:
            Resulting state returned by LangGraph.
        """

        result = self.app.invoke(state)

        return PaperlessAgentState.model_validate(result)

    def format_result(self, final_state) -> Answer:
        return Answer(answer=final_state.result)
