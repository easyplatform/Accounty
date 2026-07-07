"""Workflow node for wiki-based context enrichment."""

from src.agent.base.node import BaseLLMNode
from src.agent.constants.constants import NodeName
from src.prompts.prompt import MarkdownPromptStore

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.output.output import Answer


class WikiNode(BaseLLMNode[AgentState]):
    """Run wiki logic for the current state."""

    def __init__(self, llm_config: LLMLogicConfig):
        """Initialize the node with LLM configuration."""
        self.llm_config = llm_config

    def run(self, state: AgentState) -> AgentState:
        """Run LLM inference and append answer to ``state.result``."""
        llm = self.build_llm()

        prompts = MarkdownPromptStore(base_dir="prompts")

        params = {"query": state.user_query}

        answer = llm.infer(
            prompt=prompts.load(prompt_type="human", prompt="wiki"),
            system=prompts.load(prompt_type="system", prompt="agent_inmation_engineer"),
            output_model=Answer,
            files=state.wiki.files if state.wiki else [],
            params=params,
        )

        state.result.append(Answer(**answer))

        return state

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.WIKI
