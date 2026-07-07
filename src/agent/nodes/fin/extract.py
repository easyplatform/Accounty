"""Workflow node for extracting FinTS transfer details from an invoice PDF."""

from __future__ import annotations

from pathlib import Path

import pymupdf
import pymupdf4llm

from src.agent.base.node import BaseLLMTaskNode
from src.agent.constants.constants import NodeName, TaskName
from src.prompts.prompt import MarkdownPromptStore
from src.schema.agent.agent_state import FinTransferAgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.output.output import FinTransferExtractAnswer


class FinTransferExtractNode(BaseLLMTaskNode[FinTransferAgentState]):
    """Extract payment details from a normal invoice PDF with an LLM call."""

    SCANNED_TEXT_THRESHOLD = 100

    def __init__(self, llm_config: LLMLogicConfig):
        self.llm_config = llm_config

    def run(self, state: FinTransferAgentState) -> dict:
        pdf_path = self._get_document_path(state=state)

        if self._is_scanned(pdf_path=pdf_path):
            answer = self._extract_scanned(pdf_path=pdf_path)
        else:
            answer = self._extract_text(pdf_path=pdf_path)

        if not answer.transfer:
            raise ValueError(f"No transfer details found in invoice: {pdf_path}")

        task = self.get_task_state(state=state)
        task.result = answer

        update = self.update_task_state(state=state, task_state=task)
        update["transfer"] = answer.transfer
        update["result"] = f"Extracted transfer from {pdf_path}."

        return update

    def _get_document_path(self, state: FinTransferAgentState) -> Path:
        path = Path(state.document_path or "")

        if not path.is_file():
            raise FileNotFoundError(f"Invoice PDF not found: {path}")

        if path.suffix.lower() != ".pdf":
            raise ValueError(f"Only PDF invoices are accepted: {path.name}")

        return path

    def _is_scanned(self, pdf_path: Path) -> bool:
        with pymupdf.open(str(pdf_path)) as document:
            text = "".join(page.get_text() for page in document)

        return len(text.strip()) < self.SCANNED_TEXT_THRESHOLD

    def _extract_text(self, pdf_path: Path) -> FinTransferExtractAnswer:
        content = pymupdf4llm.to_markdown(str(pdf_path))
        prompts = MarkdownPromptStore()

        return self._save_call_llm_with_model_retry(
            prompt=prompts.load(
                prompt_type="human",
                prompt="fin_transfer_extract",
            ),
            system=prompts.load(
                prompt_type="system",
                prompt="agent_document_engineer",
            ),
            output_model=FinTransferExtractAnswer,
            params={
                "content": content,
                "document_path": str(pdf_path),
            },
        )

    def _extract_scanned(self, pdf_path: Path) -> FinTransferExtractAnswer:
        prompts = MarkdownPromptStore()

        return self._save_call_llm_with_model_retry(
            prompt=prompts.load(
                prompt_type="human",
                prompt="fin_transfer_extract_scanned",
            ),
            system=prompts.load(
                prompt_type="system",
                prompt="agent_document_engineer",
            ),
            output_model=FinTransferExtractAnswer,
            params={"document_path": str(pdf_path)},
            input=[str(pdf_path)],
        )

    def get_node_name(self) -> NodeName:
        return NodeName.FIN_TRANSFER_EXTRACT

    def get_task_name(self) -> TaskName:
        return TaskName.FIN_TRANSFER_EXTRACT

    def get_task_description(self) -> str:
        return "Extract FinTS transfer details from an invoice PDF with an LLM"
