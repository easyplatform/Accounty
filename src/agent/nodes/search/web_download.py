"""Workflow node for downloading document files from web search results."""

import tempfile

from pathlib import Path

from src.agent.base.node import BaseTaskNode

from src.agent.constants.constants import NodeName, TaskName

from src.helper.filesystem import FileSystemHelper
from src.helper.register import get_logger

from src.schema.agent.agent_state import AgentState
from src.schema.websearch.websearch import (
    SearchQuery,
    SearchResponse,
    WebDownloadAnswer,
    WebSearchAnswer,
)

from src.websearch.searxng import SearxngSearchClient


class WebDownloadNode(BaseTaskNode[AgentState]):
    """Search scientific sources for documents and download them locally."""

    DOCUMENT_SEARCH_CATEGORY = "science"

    def __init__(
        self,
        download_folder: str | None = None,
        document_search_limit: int = 5,
    ):
        """Initialize the node with download and search settings.

        Args:
            download_folder: Target folder for downloaded files. Defaults to
                a dedicated folder inside the system temp directory.
            document_search_limit: Result limit per scientific search query.
        """
        self.download_folder = download_folder
        self.document_search_limit = document_search_limit

    def _get_web_answer(self, state: AgentState) -> WebSearchAnswer | None:
        result = None

        if TaskName.WEB in state.tasks:
            web_result = state.tasks[TaskName.WEB].result

            if isinstance(web_result, WebSearchAnswer):
                result = web_result

        return result

    def _ensure_download_folder(self) -> Path:
        folder = self.download_folder

        if not folder:
            folder = FileSystemHelper.join_path(
                tempfile.gettempdir(), "spark_web_downloads"
            )

        return FileSystemHelper.ensure_folder(folder)

    def _log_warning(self, message: str, error: Exception) -> None:
        get_logger().emit(
            level="WARNING",
            event_type="node.non_fatal",
            message=message,
            component="node",
            name=str(self.get_node_name()),
            error=str(error),
        )

    def _search_documents(
        self, client: SearxngSearchClient, web_answer: WebSearchAnswer
    ) -> list[SearchResponse]:
        """Run a scientific document search for each web search query.

        The web task searches the ``general`` category; this dedicated
        search reuses the same diversified queries against the
        ``science`` category, whose results carry direct document links.
        """
        responses = []

        for search_response in web_answer.search_responses:
            if not search_response.query:
                continue

            query = SearchQuery(
                query=search_response.query,
                category=self.DOCUMENT_SEARCH_CATEGORY,
                limit=self.document_search_limit,
            )

            try:
                responses.append(client.search(query=query))
            except Exception as exc:
                self._log_warning("Document search failed", exc)

        return responses

    def run(self, state: AgentState) -> dict:
        """Search for documents, download them, and store the file paths.

        Args:
            state: Current agent state.

        Returns:
            Graph update payload containing updated task state.
        """
        web_answer = self._get_web_answer(state=state)
        if not web_answer:
            raise ValueError("Web search result missing")

        client = SearxngSearchClient()
        folder = self._ensure_download_folder()

        responses = self._search_documents(client=client, web_answer=web_answer)
        responses += web_answer.search_responses

        files = []
        seen_urls = set()

        for response in responses:
            for result in response.results:
                url = client.resolve_document_url(result)

                if not url or not result.use or url in seen_urls:
                    continue
                seen_urls.add(url)

                try:
                    files.append(str(client.download(url=url, folder=folder)))
                except Exception as exc:
                    self._log_warning("Document download failed", exc)

        task = self.get_task_state(state=state)
        task.result = WebDownloadAnswer(files=files)

        return self.update_task_state(state=state, task_state=task)

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.WEB_DOWNLOAD

    def get_task_name(self) -> TaskName:
        """Return this node's task key."""
        return TaskName.WEB_DOWNLOAD

    def get_task_description(self) -> str:
        """Describe the task represented by this node."""
        return (
            "This Task runs a scientific document search for the web search "
            "queries, downloads the found document files, and stores them "
            "in local temp storage"
        )
