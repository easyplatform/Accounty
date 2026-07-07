"""Workflow node for web-research task execution."""

import trafilatura

from src.agent.base.node import BaseLLMTaskNode

from src.agent.constants.constants import NodeName, TaskName

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.websearch.websearch import (
    DiversificationOutput,
    SearchResponse,
    SearchResultsMarkdown,
    SearchQuery,
    WebSearchAnswer,
)

from src.schema.output.output import Answer
from src.prompts.prompt import MarkdownPromptStore
from src.websearch.searxng import SearxngSearchClient


class WebResearchNode(BaseLLMTaskNode[AgentState]):
    """Run web research and store the task result."""

    def __init__(self, llm_config: LLMLogicConfig, save_file: bool = False):
        """Initialize the node with LLM configuration."""
        self.llm_config = llm_config
        self.save_file = save_file

    def _extract_main_text(self, url: str) -> str:
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            return ""

        text = trafilatura.extract(
            downloaded, output_format="markdown", with_metadata=True
        )
        return text or ""

    def _deduplicate_results(self, results: list[SearchResponse]):
        seen_urls = set()

        for result in results:

            for content in result.results:
                url = str(content.url).strip()
                if url in seen_urls:
                    content.use = False
                else:
                    seen_urls.add(url)

    def _results_to_markdown(
        self,
        original_query: str,
        queries_results: list[SearchResponse],
        max_extract: int = 10000,
    ) -> SearchResultsMarkdown:
        lines = []
        lines.append("# Research Results")
        lines.append("")
        lines.append("## Original Query")
        lines.append(original_query)
        lines.append("")
        lines.append("## Search Queries")

        for query in queries_results:
            lines.append(f"- {query.query}\n")

        lines.append("")
        lines.append("## Results")

        enriched_results = []

        for search_response in queries_results:
            for index, result in enumerate(search_response.results, start=1):
                if not result.use:
                    continue

                extracted_text = self._extract_main_text(str(result.url))

                result.extracted_text = extracted_text

                lines.append(f"### {index}. {result.title}")
                lines.append(f"- URL: {result.url}")
                lines.append(f"- Search Query: {search_response.query}")

                if extracted_text:
                    lines.append("")
                    lines.append("#### Extracted Text")
                    lines.append(extracted_text[:max_extract])
                else:
                    lines.append("- Extracted Text: No clean text could be extracted.")

                lines.append("")

        markdown = "\n".join(lines)

        return SearchResultsMarkdown(
            markdown=markdown,
            results=enriched_results,
        )

    def run(self, state: AgentState) -> dict:
        """Execute research logic and update this task's state.

        Args:
            state: Current agent state.

        Returns:
            Graph update payload containing updated task state.
        """
        prompts = MarkdownPromptStore()

        diversification_params = {
            "query": state.user_query,
        }

        diversification_result = self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="diversification"),
            system=prompts.load(
                prompt_type="system", prompt="agent_information_engineer"
            ),
            output_model=DiversificationOutput,
            params=diversification_params,
        )

        search_queries: list[SearchQuery] = []
        for query in diversification_result.search_queries:
            search_queries.append(
                SearchQuery(query=query, limit=diversification_result.min_results)
            )

        web_search_response: list[SearchResponse] = list()
        search_client = SearxngSearchClient()
        for query in search_queries:
            results = search_client.search(query=query)
            web_search_response.append(results)

        self._deduplicate_results(web_search_response)

        markdown_result = self._results_to_markdown(
            original_query=state.user_query,
            queries_results=web_search_response,
        )

        if self.save_file:
            self.write_result_to_file(
                state=state,
                result=markdown_result.markdown,
                filename=f"{TaskName.WEB}.txt",
            )

        evaluation_params = {
            "query": state.user_query,
            "search_results_markdown": markdown_result.markdown,
        }

        result: Answer = self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="evaluation"),
            system=prompts.load(
                prompt_type="system", prompt="agent_information_engineer"
            ),
            output_model=Answer,
            params=evaluation_params,
        )

        task = self.get_task_state(state=state)
        task.result = WebSearchAnswer(
            answer=result.answer,
            search_responses=web_search_response,
        )

        return self.update_task_state(state=state, task_state=task)

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.WEB

    def get_task_name(self) -> TaskName:
        """Return this node's task key."""
        return TaskName.WEB

    def get_task_description(self) -> str:
        """Describe the task represented by this node."""
        return "This Task searches the web based on the user query"
