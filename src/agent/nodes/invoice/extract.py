"""Workflow node for extracting invoice data from a timesheet PDF."""

from pathlib import Path

import pymupdf4llm

from src.agent.base.node import BaseLLMTaskNode
from src.agent.constants.constants import NodeName, TaskName
from src.helper.register import get_config_value, register_config
from src.prompts.prompt import MarkdownPromptStore
from src.schema.agent.agent_state import InvoiceAgentState
from src.schema.agent.llm_logic import LLMLogicConfig
from src.schema.output.output import InvoiceTimesheetExtraction


class InvoiceExtractNode(BaseLLMTaskNode[InvoiceAgentState]):
    """Extract target template, consultant, and hours from a timesheet PDF."""

    def __init__(self, llm_config: LLMLogicConfig):
        self.llm_config = llm_config

    def _get_document_path(self, state: InvoiceAgentState) -> Path:
        path = Path(state.document_path)

        if not path.is_file():
            raise ValueError(f"Timesheet PDF not found: {path}")

        if path.suffix.lower() != ".pdf":
            raise ValueError(f"Only PDF timesheets are accepted: {path.name}")

        return path

    def run(self, state: InvoiceAgentState) -> dict:
        pdf_path = self._get_document_path(state=state)
        timesheet_markdown = self._extract_markdown(pdf_path=pdf_path)
        prompts = MarkdownPromptStore()

        result: InvoiceTimesheetExtraction = self._save_call_llm_with_model_retry(
            prompt=prompts.load(
                prompt_type="human",
                prompt="invoice_timesheet_extract",
            ),
            system=prompts.load(
                prompt_type="system",
                prompt="agent_document_engineer",
            ),
            output_model=InvoiceTimesheetExtraction,
            params={
                "document_path": str(pdf_path),
                "timesheet_markdown": timesheet_markdown,
                "template_hints": self._get_template_hints(),
                "consultant_hints": self._get_consultant_hints(),
            },
        )

        task = self.get_task_state(state=state)
        task.result = result

        return self.update_task_state(state=state, task_state=task)

    def get_node_name(self) -> NodeName:
        return NodeName.INVOICE_EXTRACT

    def get_task_name(self) -> TaskName:
        return TaskName.INVOICE_EXTRACT

    def get_task_description(self) -> str:
        return "Extract invoice template, consultant names, and summed hours from timesheet PDF markdown"

    def _extract_markdown(self, pdf_path: Path) -> str:
        markdown = pymupdf4llm.to_markdown(str(pdf_path)).strip()
        if not markdown:
            raise ValueError(f"No markdown text could be extracted from timesheet PDF: {pdf_path}")

        return markdown

    def _get_template_hints(self) -> str:
        return self._get_config_value("INVOICE_TEMPLATE_HINTS") or (
            '- Use "generic" when no more specific public template key is visible.'
        )

    def _get_consultant_hints(self) -> str:
        return self._get_config_value("INVOICE_CONSULTANT_HINTS") or (
            "- Extract the consultant identifier exactly as it appears in the "
            "timesheet, and make sure it matches an INVOICE_RATES key."
        )

    def _get_config_value(self, key: str) -> str | None:
        try:
            return get_config_value(key)
        except RuntimeError:
            register_config()
            return get_config_value(key)
