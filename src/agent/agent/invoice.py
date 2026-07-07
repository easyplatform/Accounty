"""Invoice agent assembly and execution entrypoint."""

from src.agent.base.agent import AbstractAgent
from src.agent.workflows.invoice import InvoiceNodes, InvoiceWorkflow
from src.schema.agent.agent_state import InvoiceAgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.output.output import Answer


class InvoiceAgent(AbstractAgent[InvoiceAgentState]):
    """Construct and run the invoice generation workflow."""

    def __init__(self, llm_config: LLMLogicConfig | None = None):
        if not llm_config:
            llm_config = LLMLogicConfig()

        nodes = InvoiceNodes(default_llm_config=llm_config)
        workflow = InvoiceWorkflow(nodes=nodes)
        self.app = workflow.compile()

    def run(self, state: InvoiceAgentState) -> InvoiceAgentState:
        result = self.app.invoke(state)
        return InvoiceAgentState.model_validate(result)

    def format_result(self, final_state: InvoiceAgentState) -> Answer:
        return Answer(answer=final_state.result)
