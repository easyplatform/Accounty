"""Workflow node for extracting content and metadata from a PDF document."""

from pathlib import Path

import pymupdf
import pymupdf4llm

from src.agent.base.node import BaseLLMTaskNode

from src.agent.constants.constants import NodeName, TaskName

from src.paperless.client import PaperlessClient, Tag

from src.prompts.prompt import MarkdownPromptStore

from src.schema.agent.agent_state import PaperlessAgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.paperless.paperless import (
    DocumentClassification,
    DocumentExtraction,
    PaperlessExtractAnswer,
)


class PaperlessExtractNode(BaseLLMTaskNode[PaperlessAgentState]):
    """Extract markdown content, date, and direction tag from a PDF."""

    SCANNED_TEXT_THRESHOLD = 100

    TAG_BY_NAME = {
        "Eingang": Tag.EINGANG,
        "Ausgang": Tag.AUSGANG,
        "Rechnung": Tag.RECHNUNG,
        "Steuer": Tag.STEUER,
        "Gutschrift": Tag.GUTSCHRIFT,
        "Bank": Tag.BANK,
        "Versicherung": Tag.VERSICHERUNG,
        "Vertrag": Tag.VERTRAG,
        "Behörde": Tag.BEHOERDE,
        "Sonstige": Tag.SONSTIGE,
    }

    def __init__(self, llm_config: LLMLogicConfig):
        """Initialize the node with LLM configuration.

        Args:
            llm_config: Provider and model settings for the extraction call.
        """
        self.llm_config = llm_config

    def _get_document_path(self, state: PaperlessAgentState) -> Path:
        """Validate the state document path and return it as a PDF path."""
        path = Path(state.document_path)

        if not path.is_file():
            raise ValueError(f"Document not found: {path}")

        if path.suffix.lower() != ".pdf":
            raise ValueError(f"Only PDF documents are accepted: {path.name}")

        return path

    def _is_scanned(self, pdf_path: Path) -> bool:
        """Treat the PDF as scanned when it contains almost no text layer."""
        with pymupdf.open(str(pdf_path)) as document:
            text = "".join(page.get_text() for page in document)

        return len(text.strip()) < self.SCANNED_TEXT_THRESHOLD

    def _get_existing_correspondents(self) -> str:
        """Return existing correspondent names as a prompt list."""
        correspondents = PaperlessClient().list_correspondents()

        names = [item["name"] for item in correspondents]

        if not names:
            return "(none yet)"

        return "\n".join(f"- {name}" for name in names)

    def _map_tags(self, result: DocumentClassification) -> list[Tag]:
        """Map the direction and additional tag names to paperless tags."""
        tags = [self.TAG_BY_NAME[result.direction]]

        for name in result.additional_tags:
            tag = self.TAG_BY_NAME.get(name)

            if tag and tag not in tags:
                tags.append(tag)

        return tags

    def _extract_scanned(self, pdf_path: Path) -> PaperlessExtractAnswer:
        """Let the LLM extract content and metadata from the page images."""
        prompts = MarkdownPromptStore()

        result: DocumentExtraction = self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="paperless_extract_scanned"),
            system=prompts.load(prompt_type="system", prompt="agent_document_engineer"),
            output_model=DocumentExtraction,
            params={"correspondents": self._get_existing_correspondents()},
            input=[str(pdf_path)],
        )

        return PaperlessExtractAnswer(
            content=result.content,
            title=result.title,
            serial_number=result.serial_number,
            correspondent=result.correspondent,
            date=result.date,
            tags=self._map_tags(result),
            scanned=True,
        )

    def _extract_text(self, pdf_path: Path) -> PaperlessExtractAnswer:
        """Extract content with pymupdf4llm and classify it with the LLM."""
        content = pymupdf4llm.to_markdown(str(pdf_path))

        prompts = MarkdownPromptStore()

        result: DocumentClassification = self._save_call_llm_with_model_retry(
            prompt=prompts.load(prompt_type="human", prompt="paperless_extract"),
            system=prompts.load(prompt_type="system", prompt="agent_document_engineer"),
            output_model=DocumentClassification,
            params={
                "content": content,
                "correspondents": self._get_existing_correspondents(),
            },
        )

        return PaperlessExtractAnswer(
            content=content,
            title=result.title,
            serial_number=result.serial_number,
            correspondent=result.correspondent,
            date=result.date,
            tags=self._map_tags(result),
            scanned=False,
        )

    def run(self, state: PaperlessAgentState) -> dict:
        """Extract content, date, and direction tag from the state document.

        Args:
            state: Current agent state containing the document path.

        Returns:
            Graph update payload containing updated task state.
        """
        pdf_path = self._get_document_path(state=state)

        if self._is_scanned(pdf_path=pdf_path):
            answer = self._extract_scanned(pdf_path=pdf_path)
        else:
            answer = self._extract_text(pdf_path=pdf_path)

        task = self.get_task_state(state=state)
        task.result = answer

        return self.update_task_state(state=state, task_state=task)

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.PAPERLESS_EXTRACT

    def get_task_name(self) -> TaskName:
        """Return this node's task key."""
        return TaskName.PAPERLESS_EXTRACT

    def get_task_description(self) -> str:
        """Describe the task represented by this node."""
        return (
            "This Task extracts the whole content as markdown, the document "
            "date, and the direction tag (Eingang/Ausgang) from a PDF "
            "document using pymupdf4llm and an LLM call"
        )
