"""FinTS transfer agent assembly and execution entrypoint."""

from src.agent.base.agent import AbstractAgent
from src.agent.workflows.fin import FinTransferNodes, FinTransferWorkflow
from src.schema.agent.agent_state import FinTransferAgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.output.output import Answer


class FinTransferAgent(AbstractAgent[FinTransferAgentState]):
    """Construct and run the FinTS money transfer workflow."""

    def __init__(self, llm_config: LLMLogicConfig | None = None):
        if not llm_config:
            llm_config = LLMLogicConfig()

        nodes = FinTransferNodes(default_llm_config=llm_config)
        workflow = FinTransferWorkflow(nodes=nodes)
        self.app = workflow.compile()

    def run(self, state: FinTransferAgentState) -> FinTransferAgentState:
        result = self.app.invoke(state)
        return FinTransferAgentState.model_validate(result)

    def format_result(self, final_state: FinTransferAgentState) -> Answer:
        return Answer(answer=final_state.result)
