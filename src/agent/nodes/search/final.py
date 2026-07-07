"""Workflow node for final web-search response assembly."""

from src.agent.base.node import BaseLLMNode

from src.agent.constants.constants import NodeName, TaskName

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.output.output import Answer
from src.schema.websearch.websearch import WebDownloadAnswer, WebSearchAnswer

from src.prompts.prompt import MarkdownPromptStore


class WebSearchFinalNode(BaseLLMNode[AgentState]):
    """Produce the final web-search result from the summary and downloaded files."""

    def __init__(self, llm_config: LLMLogicConfig):
        """Initialize the node with LLM configuration."""
        self.llm_config = llm_config

    def _get_web_answer(self, state: AgentState) -> WebSearchAnswer | None:
        result = None

        if TaskName.WEB in state.tasks:
            web_result = state.tasks[TaskName.WEB].result

            if isinstance(web_result, WebSearchAnswer):
                result = web_result

        return result

    def _get_downloaded_files(self, state: AgentState) -> list[str]:
        files = []

        if TaskName.WEB_DOWNLOAD in state.tasks:
            download_result = state.tasks[TaskName.WEB_DOWNLOAD].result

            if isinstance(download_result, WebDownloadAnswer):
                files = download_result.files

        return files

    def run(self, state: AgentState) -> dict:
        """Build the final answer from the web summary and downloaded files.

        Args:
            state: Current agent state.

        Returns:
            Dictionary update containing the final ``result`` field.
        """
        web_answer = self._get_web_answer(state=state)
        if not web_answer:
            raise ValueError("Web search result missing")

        files = self._get_downloaded_files(state=state)

        prompts = MarkdownPromptStore()

        documents = "\n".join(f"- {file}" for file in files)

        final_params = {
            "query": state.user_query,
            "web_summary": web_answer.answer,
            "documents": documents or "No documents were downloaded.",
        }

        result: Answer = self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="web_final"),
            system=prompts.load(
                prompt_type="system", prompt="agent_information_engineer"
            ),
            output_model=Answer,
            params=final_params,
            input=files or None,
        )

        return {"result": result.answer}

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.FINAL
