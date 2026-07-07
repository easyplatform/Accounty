"""Workflow node for persisting web-search results into the brain folder."""

import os
import re

from datetime import datetime
from pathlib import Path

from src.agent.base.node import BaseLLMNode

from src.agent.constants.constants import NodeName, TaskName

from src.helper.filesystem import FileSystemHelper

from src.schema.agent.agent_state import AgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.websearch.websearch import (
    BrainFilename,
    WebDownloadAnswer,
    WebSearchAnswer,
)

from src.prompts.prompt import MarkdownPromptStore


class BrainNode(BaseLLMNode[AgentState]):
    """Store the final web-search result and its files in the brain folder."""

    RESULTS_SUBFOLDER = "websearch/results"
    FILES_SUBFOLDER = "websearch/files"

    MAX_FILENAME_LENGTH = 80
    MAX_RESULT_EXCERPT = 2000

    def __init__(
        self,
        llm_config: LLMLogicConfig,
        brain_folder: str | None = None,
    ):
        """Initialize the node with LLM configuration and brain location.

        Args:
            llm_config: Provider and model settings for the filename call.
            brain_folder: Root folder of the brain. Defaults to the
                ``BRAIN_FOLDER`` environment variable or ``brain``.
        """
        self.llm_config = llm_config
        self.brain_folder = brain_folder

    def _get_brain_folder(self) -> Path:
        folder = self.brain_folder

        if not folder:
            folder = os.getenv("BRAIN_FOLDER", "brain")

        return FileSystemHelper.to_path(folder)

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

    def _normalize_filename(self, filename: str) -> str:
        name = FileSystemHelper.safe_filename(filename).lower()
        name = re.sub(r"[^a-z0-9-]+", "-", name)
        name = re.sub(r"-+", "-", name).strip("-")

        if not name:
            name = "websearch-result"

        return name[: self.MAX_FILENAME_LENGTH]

    def _generate_filename(self, state: AgentState) -> str:
        """Ask the LLM for a meaningful filename, falling back to the query."""
        try:
            prompts = MarkdownPromptStore()

            filename_params = {
                "query": state.user_query,
                "result": state.result[: self.MAX_RESULT_EXCERPT],
            }

            result: BrainFilename = self._save_call_llm_with_model_retry(
                prompt=prompts.load(prompt_type="human", prompt="brain_filename"),
                system=prompts.load(
                    prompt_type="system", prompt="agent_information_engineer"
                ),
                output_model=BrainFilename,
                params=filename_params,
            )
            filename = result.filename

        except Exception:
            filename = state.user_query

        return self._normalize_filename(filename)

    def _build_unique_path(self, folder: Path, filename: str) -> Path:
        path = FileSystemHelper.join_path(folder, filename)

        counter = 1
        while FileSystemHelper.exists(path):
            stem = Path(filename).stem
            suffix = Path(filename).suffix
            path = FileSystemHelper.join_path(folder, f"{stem}-{counter}{suffix}")
            counter += 1

        return path

    def _move_files(self, files: list[str], files_folder: Path) -> dict[str, str]:
        """Move downloaded files into the brain and return old-to-new paths."""
        moved = {}

        for source in files:
            if not source or not FileSystemHelper.is_file(source):
                continue

            destination = self._build_unique_path(files_folder, Path(source).name)
            FileSystemHelper.move_file(source, destination, overwrite=False)

            moved[source] = str(destination)

        return moved

    def _build_markdown(
        self,
        state: AgentState,
        web_answer: WebSearchAnswer | None,
        files: list[str],
        result_text: str,
    ) -> str:
        lines = []
        lines.append("---")
        lines.append(f"created: {datetime.now().isoformat(timespec='seconds')}")
        lines.append(f"user_query: {state.user_query}")

        if web_answer:
            lines.append("search_queries:")
            for search_response in web_answer.search_responses:
                lines.append(f"  - {search_response.query}")

            lines.append("sources:")
            for search_response in web_answer.search_responses:
                for result in search_response.results:
                    if result.use:
                        lines.append(f"  - {result.url}")

        if files:
            lines.append("files:")
            for file in files:
                lines.append(f"  - {file}")

        lines.append("---")
        lines.append("")
        lines.append(result_text)

        return "\n".join(lines)

    def run(self, state: AgentState) -> dict:
        """Persist the final result and downloaded files into the brain.

        Args:
            state: Current agent state.

        Returns:
            Dictionary update containing the ``result`` with rewritten
            file links pointing into the brain folder.
        """
        brain_folder = self._get_brain_folder()
        results_folder = FileSystemHelper.ensure_folder(
            FileSystemHelper.join_path(brain_folder, self.RESULTS_SUBFOLDER)
        )
        files_folder = FileSystemHelper.ensure_folder(
            FileSystemHelper.join_path(brain_folder, self.FILES_SUBFOLDER)
        )

        web_answer = self._get_web_answer(state=state)
        files = self._get_downloaded_files(state=state)

        result_text = state.result

        moved = self._move_files(files=files, files_folder=files_folder)
        for source, destination in moved.items():
            result_text = result_text.replace(source, destination)

        filename = self._generate_filename(state=state)
        file_path = self._build_unique_path(results_folder, f"{filename}.md")

        markdown = self._build_markdown(
            state=state,
            web_answer=web_answer,
            files=list(moved.values()),
            result_text=result_text,
        )

        FileSystemHelper.write_file(file_path, markdown)

        return {"result": result_text}

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.BRAIN
