"""Workflow node for development-definition task execution."""

from src.agent.base.node import BaseEvaluatedTaskNode
from src.agent.constants.constants import NodeName, TaskName

from src.prompts.prompt import MarkdownPromptStore

from src.schema.agent.agent_state import AgentState, TaskState
from src.schema.output.output import Answer, EvalAnswer
from src.schema.agent.llm_logic import LLMLogicConfig


def _get_files(state: AgentState) -> list:
    files = list()
    for dev_list in state.input.devdef:
        files.extend(dev_list.definition)
    return files


class DevDeSiteNode(BaseEvaluatedTaskNode):
    """Run development-definition logic and evaluation."""

    def __init__(self, llm_config: LLMLogicConfig):
        """Initialize the node with LLM configuration."""
        self.llm_config = llm_config

    def _get_feedback(self, state: AgentState) -> str:
        result = "No feedback available"

        if TaskName.DEFDEV_ALLSITE in state.tasks:
            result = state.tasks[TaskName.DEFDEV_ALLSITE].evaluation.feedback

        return result

    def generate_answer(self, state: AgentState, task_state: TaskState) -> Answer:
        """Generate a development-definition answer for current state."""
        prompts = MarkdownPromptStore()

        params = {"query": state.user_query, "eval": self._get_feedback(state=state)}

        return self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="devdef_all_site"),
            system=prompts.load(prompt_type="system", prompt="agent_inmation_engineer"),
            output_model=Answer,
            input=_get_files(state=state),
            params=params,
        )

    def evaluate_answer(self, state: AgentState, task_state: TaskState) -> EvalAnswer:
        """Evaluate the latest development-definition answer."""
        prompts = MarkdownPromptStore()

        params = {
            "query": state.user_query,
            "answer": task_state.result.answer,
        }

        return self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="eval"),
            system=prompts.load(prompt_type="system", prompt="agent_inmation_engineer"),
            output_model=EvalAnswer,
            input=_get_files(state=state),
            params=params,
        )

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.DEFDEV_ALLSITE

    def get_task_name(self) -> TaskName:
        """Return this node's task key."""
        return TaskName.DEFDEV_ALLSITE

    def get_success_node_name(self) -> NodeName:
        """Return the next node after successful completion."""
        return NodeName.FINAL

    def get_task_description(self) -> str:
        """Describe the task represented by this node."""
        return "This node checks the Specification documents against the user query for the whole site."
