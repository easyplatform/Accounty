"""Workflow node for web-research task execution."""

from src.agent.base.node import BaseLLMTaskNode

from src.agent.constants.constants import NodeName, TaskName

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig

from src.schema.output.output import ResearchPlannerOutput
from src.prompts.prompt import MarkdownPromptStore


class ResearchPlannerNode(BaseLLMTaskNode[AgentState]):
    """Run web research and store the task result."""

    def __init__(self, llm_config: LLMLogicConfig):
        """Initialize the node with LLM configuration."""
        self.llm_config = llm_config

    def run(self, state: AgentState) -> dict:
        """Execute research logic and update this task's state.

        Args:
            state: Current agent state.

        Returns:
            Graph update payload containing updated task state.
        """
        prompts = MarkdownPromptStore(base_dir="src/prompts")

        planner_params = {
            "query": state.user_query,
        }

        result: ResearchPlannerOutput = self._save_call_llm_with_model_retry(
            output_model=ResearchPlannerOutput,
            prompt=prompts.load(prompt_type="human", prompt="diversification"),
            system=prompts.load(
                prompt_type="system", prompt="agent_information_engineer"
            ),
            params=planner_params,
        )

        task = self.get_task_state(state=state)
        task.result = result

        return self.update_task_state(state=state, task_state=task)

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.RESEARCH_PLANNER

    def get_task_name(self) -> TaskName:
        """Return this node's task key."""
        return TaskName.RESEARCH_PLANNER

    def get_task_description(self) -> str:
        """Describe the task represented by this node."""
        return "This Task searches the web based on the user query"
