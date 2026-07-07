"""Workflow node for code-analysis task execution."""

from src.agent.base.node import BaseEvaluatedTaskNode
from src.agent.constants.constants import NodeName, TaskName

from src.prompts.prompt import MarkdownPromptStore

from src.schema.agent.agent_state import AgentState, TaskState
from src.schema.output.output import Answer, EvalAnswer
from src.schema.agent.llm_logic import LLMLogicConfig


class CodeNode(BaseEvaluatedTaskNode):
    """Run code-analysis logic and evaluation."""

    def __init__(self, llm_config: LLMLogicConfig):
        """Initialize the node with LLM configuration."""
        self.llm_config = llm_config

    def _get_specification(self, state: AgentState) -> str:
        result = "No specification available"

        if TaskName.DEFDEV in state.tasks:
            result = state.tasks[TaskName.DEFDEV].result.answer

        return result

    def _get_feedback(self, state: AgentState) -> str:
        result = "No feedback available"

        if TaskName.CODE in state.tasks:
            result = state.tasks[TaskName.CODE].evaluation.feedback

        return result

    def generate_answer(self, state: AgentState, task_state: TaskState) -> Answer:
        """Generate a code-analysis answer for current state."""
        prompts = MarkdownPromptStore()

        params = {
            "query": state.user_query,
            "specification": self._get_specification(state=state),
            "eval": self._get_feedback(state=state),
        }

        return self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="code"),
            system=prompts.load(prompt_type="system", prompt="agent_inmation_engineer"),
            output_model=Answer,
            input=state.input.usecase.code if state.input.usecase else [],
            params=params,
        )

    def evaluate_answer(self, state: AgentState, task_state: TaskState) -> EvalAnswer:
        """Evaluate the latest code-analysis answer."""
        prompts = MarkdownPromptStore()

        params = {
            "query": state.user_query,
            "answer": task_state.result.answer,
        }
        return self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="eval"),
            system=prompts.load(prompt_type="system", prompt="agent_inmation_engineer"),
            output_model=EvalAnswer,
            input=state.input.usecase.code if state.input.usecase else [],
            params=params,
        )

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.CODE

    def get_task_name(self) -> TaskName:
        """Return this node's task key."""
        return TaskName.CODE

    def get_success_node_name(self) -> NodeName:
        """Return the next node after successful completion."""
        return NodeName.FINAL

    def get_task_description(self) -> str:
        """Describe the task represented by this node."""
        return "This node checks the whole code base against the give user query."
