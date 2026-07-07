"""Workflow node for web-research task execution."""

from src.agent.base.node import BaseSubAgentNode
from src.agent.agent.web_search import WebSearchAgent

from src.agent.constants.constants import NodeName, TaskName

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig

from src.schema.output.output import Answer, EvaluationOutput, ResearchPlannerOutput
from src.prompts.prompt import MarkdownPromptStore


class ResearchExeNode(BaseSubAgentNode[AgentState, AgentState]):
    """Run web research and store the task result."""

    def __init__(self, llm_config: LLMLogicConfig):
        """Initialize the node with LLM configuration."""
        self.llm_config = llm_config

    def _format_web_result(self, web_result: AgentState) -> str:
        """Format one web-search subagent result."""
        result = "---------------------------------------------------------------------------------\n\n"
        result += f"This section is analysing the user query from this angel: {web_result.user_query}\n\n"
        result += web_result.result

        return result
    
    def _build_sub_agent(self) -> WebSearchAgent:
        """Create the web-search subagent used for each research topic."""
        return WebSearchAgent()

    def _get_planner(self, state: AgentState) -> ResearchPlannerOutput:
        result = None

        if TaskName.RESEARCH_PLANNER in state.tasks:
            result: ResearchPlannerOutput = state.tasks[
                TaskName.RESEARCH_PLANNER
            ].result

        return result

    def _build_topic_states(self, topics: list[str]) -> list[AgentState]:
        """Build subagent states for research topics."""
        return [AgentState(user_query=topic) for topic in topics]

    def run(self, state: AgentState) -> dict:
        """Execute research logic and update this task's state.

        Args:
            state: Current agent state.

        Returns:
            Graph update payload containing updated task state.
        """
        planner = self._get_planner(state=state)
        if not planner:
            raise ValueError("Planner result missing")

        web_states: list[dict] = self._run_sub_agents_parallel_sync(
            self._build_topic_states(topics=planner.topics)
        )

        result = f"This is thew result of the web research for the user query {state.user_query}\n."
        result += (
            f"Each section below is analysing the user question from a specific angle."
        )

        for web_state in web_states:
            result += self._format_web_result(web_result=web_state)

        prompts = MarkdownPromptStore()

        for num in range(0, 3):

            params = {
                "query": state.user_query,
                "criteria": str(planner.acceptance_criteria),
                "results": result,
            }

            research_output: EvaluationOutput = self._save_call_llm_with_model_retry(
                prompt=prompts.load(prompt_type="human", prompt="research_eval"),
                system=prompts.load(
                    prompt_type="system", prompt="agent_inmation_engineer"
                ),
                output_model=EvaluationOutput,
                params=params,
            )

            if not research_output.matching_criteria:
                topic = [research_output.additional_topic]
                web_state: list[dict] = self._run_sub_agents_parallel_sync(
                    self._build_topic_states(topics=topic)
                )
                if len(web_state) == 1:
                    result += self._format_web_result(web_result=web_state[0])
            else:
                break

        params = {
            "query": state.user_query,
            "criteria": str(planner.acceptance_criteria),
            "result": result,
        }

        answer: Answer = self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="eval_final"),
            system=prompts.load(prompt_type="system", prompt="agent_inmation_engineer"),
            output_model=Answer,
            params=params,
        )

        result = {
            "result": answer.answer,
        }

        return result

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.RESEARCH_EXE

    def get_task_name(self) -> TaskName:
        """Return this node's task key."""
        return TaskName.RESEARCH_EXE

    def get_task_description(self) -> str:
        """Describe the task represented by this node."""
        return "This Task searches the web based on the user query"
