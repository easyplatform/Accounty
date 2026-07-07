"""Pydantic models describing agent runtime state."""

from __future__ import annotations

from src.schema.usecase.usecase import Wiki, UseCase, DevDef
from src.schema.output.output import AnswerBase, FinTransferExecutionAnswer, InvoiceSummary
from src.schema.console.console import TextFileBatchInput
from src.schema.fin.fin import MoneyTransfer

from pydantic import BaseModel, Field, model_validator

from src.agent.constants.constants import TaskName

from typing import List

from src.schema.invoice import InvoiceTemplate


class AgentStateBase(BaseModel):
    """Base state fields shared by all agent workflows."""

    user_query: str
    result: str = Field(default="No result yet.")
    error_message: str | None = None


class InputBase(BaseModel):
    """User input base container."""
    pass


class Input(InputBase):
    """Refined User input container for a whole use case."""

    wiki: Wiki | None = None
    usecase: UseCase | None = None


class DevInput(InputBase):
    """Refined User input container for all DevDefinition for a site."""

    devdef: List[DevDef] | None = None


class EvaluationState(BaseModel):
    """Evaluation metadata used by retry-capable task nodes."""

    ok: bool | None = None
    feedback: str = Field(default="No feedback available.")
    retry_count: int = 0
    max_retries: int = 2


class TaskState(BaseModel):
    """Per-task state container stored in ``AgentState.tasks``."""

    result: AnswerBase | None = None
    description: str | None = None
    node: TaskName | None = None
    evaluation: EvaluationState = Field(default_factory=EvaluationState)

class ConsoleAgentState(AgentStateBase):
    executed_tasks: str
    actual_task: str
    task_plan: str
    console_log : str
    files: TextFileBatchInput | None = None
    #console: LinuxConsole

class AgentState(AgentStateBase):
    """Full workflow state passed between graph nodes."""

    input: InputBase | None = None
    tasks: dict[TaskName, TaskState] = Field(default_factory=dict)

    
class ProjectAgentState(AgentState):
    """Full workflow state passed between graph nodes."""

    base_folder: str
    project_name: str


class PaperlessAgentState(AgentState):
    """Workflow state for the paperless document upload workflow."""

    document_path: str


class InvoiceAgentState(AgentState):
    """Workflow state for generating invoice PDFs from a timesheet PDF."""

    document_path: str
    next_invoice_numbers: List[str] = Field(min_length=2, max_length=2)
    invoice_date: str | None = None
    output_dir: str = "invoice_output"
    invoices: List[InvoiceTemplate] = Field(default_factory=list)
    invoice_pdfs: List[str] = Field(default_factory=list)
    invoice_summaries: List[InvoiceSummary] = Field(default_factory=list)


class FinTransferAgentState(AgentState):
    """Workflow state for approving and executing FinTS money transfers."""

    account_iban: str
    document_path: str | None = None
    transaction_file_path: str | None = None
    transfer: MoneyTransfer | None = None
    transfer_result: FinTransferExecutionAnswer | None = None

    @model_validator(mode="after")
    def normalize_document_path(self) -> "FinTransferAgentState":
        if not self.document_path:
            self.document_path = self.transaction_file_path
        if not self.transaction_file_path:
            self.transaction_file_path = self.document_path
        if not self.document_path:
            raise ValueError("document_path is required.")
        return self
