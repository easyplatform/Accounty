"""Schema models for task answers and evaluations."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Any, List, Optional
from src.schema.console.console import ConsoleInput
from src.schema.fin.fin import MoneyTransfer
from src.schema.invoice import InvoiceTemplate

class AnswerBase(BaseModel):
    """Base class for answer-like payloads."""

    pass


class Answer(AnswerBase):
    """Generic free-text answer payload."""

    answer: str = Field(description="Put your answer in markdown format here")

class AnswerWeb(AnswerBase):
    """Generic free-text answer payload."""
    
    answer: str = Field(description="Put your requirements in markdown format here")
    queries: List[str] = Field(
        default_factory=list,
        max_length=5,
        description="Here you can add max 5 web search requests for open questions and points. This is optional. Only ask for web search in case of open points."
    )

class ResearchAnswer(AnswerBase):
    """Answer payload extended with optional web research material."""

    web_result: str | None = None


class EvalAnswer(AnswerBase):
    """Evaluation feedback payload for retry-capable tasks."""

    feedback: str = Field(default="", description="Put your feedback here")
    ok: bool = Field(
        default=False,
        description="In case your feedback is positive put true here otherwise false",
    )


class ResearchPlannerOutput(AnswerBase):
    user_intent: str = Field(
        description="Short summary of what the user wants to know."
    )
    topics: List[str] = Field(
        min_length=5,
        description="At least 5 research topics derived from the user prompt.",
    )
    acceptance_criteria: List[str] = Field(
        description="Concrete points that must be covered before the research is considered complete."
    )


class EvaluationOutput(BaseModel):
    matching_criteria: bool = Field(
        description="True if the research results satisfy the acceptance criteria, otherwise false."
    )
    additional_topic: Optional[str] = Field(
        description="Focused follow-up research topic to search next if the criteria are not yet met. Use an empty string if the criteria are met."
    )
    reasoning: Optional[str] = Field(
        default="",
        description="Short explanation of why the criteria are met or not met.",
    )
    missing_points: Optional[List[str]] = Field(
        default=[],
        description="Concrete acceptance criteria or content gaps that are still missing.",
    )

    @model_validator(mode="after")
    def validate_additional_topics(self):
        if not self.matching_criteria and not self.additional_topic:
            raise ValueError(
                "additional_topics must not be empty when matching_criteria is False"
            )
        return self
    
class ImplementationTaskMarkdown(BaseModel):
    execution_order: int = Field(
        ...,
        ge=1,
        description=(
            "Sequential execution order of the task. "
            "Lower numbers must be executed before higher numbers."
        ),
    )

    markdown: str = Field(
        ...,
        description=(
            "Complete Markdown document for this implementation task. "
            "The Markdown must contain exactly three main sections: "
            "1. Environment Preparation, 2. Implementation, 3. Testing."
        ),
    )


class ImplementationTaskList(AnswerBase):
    tasks: List[ImplementationTaskMarkdown] = Field(
        ...,
        description=(
            "Ordered list of implementation task Markdown documents. "
            "Each task must be independently understandable and executable."
        ),
    )

    queries: List[str] = Field(
        default_factory=list,
        max_length=5,
        description="Here you can add max 5 web search requests for open questions and points. This is optional. Only ask for web search in case of open points."
    )
    
class ConsoleCommandOutput(AnswerBase):
    commands: ConsoleInput
    queries: List[str] = Field(
        default_factory=list,
        max_length=5,
        description="Here you can add max 5 web search requests for open questions and points. This is optional. Only ask for web search in case of open points."
    )
    
class ConsoleEvalCommandOutput(AnswerBase):
    is_correct: bool
    updated_task: Optional[str] = Field(default="")


class Answer(BaseModel):
    answer: str


class InvoiceTimesheetLine(BaseModel):
    """One billable timesheet line extracted for invoice generation."""

    invoice_template: str = Field(
        description=(
            "Target invoice template key derived from the timesheet and configured "
            "invoice extraction hints."
        ),
    )
    consultant: str = Field(
        description=(
            "Consultant key or name as configured by INVOICE_RATES and the "
            "invoice extraction hints."
        ),
    )
    hours: float = Field(
        gt=0,
        description=(
            "Total billable hours for this consultant and invoice template. "
            "All repeated rows for the same consultant and template must be summed."
        ),
    )

    @field_validator("invoice_template", "consultant")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value must not be empty.")
        return value


class InvoiceTimesheetExtraction(AnswerBase):
    """LLM output extracted from a timesheet for invoice generation."""

    billing_month: str = Field(
        default="",
        description="Billing month from the timesheet, e.g. Juni. Empty if unknown.",
    )
    billing_year: int | None = Field(
        default=None,
        description="Billing year from the timesheet. Null if unknown.",
    )
    lines: List[InvoiceTimesheetLine] = Field(
        min_length=1,
        description=(
            "Summed billable lines extracted from the timesheet. Return only one "
            "line per consultant per invoice template."
        ),
    )


class InvoiceLineSummary(BaseModel):
    """Human-readable summary of one generated invoice line."""

    consultant: str
    hours: str
    hourly_rate: str
    amount: str


class InvoiceSummary(BaseModel):
    """Human-readable summary of one generated invoice."""

    invoice_number: str
    template_filename: str
    invoice_date: str
    billing_month: str
    billing_year: str
    consultants: List[str] = Field(default_factory=list)
    line_items: List[InvoiceLineSummary] = Field(default_factory=list)
    total: str
    tax_rate: str = ""
    tax_amount: str = ""
    grand_total: str
    pdf_path: str


class InvoiceGenerationAnswer(AnswerBase):
    """Generated invoices, PDF paths, and invoice summaries."""

    invoices: List[InvoiceTemplate] = Field(default_factory=list)
    pdf_paths: List[str] = Field(default_factory=list)
    summaries: List[InvoiceSummary] = Field(default_factory=list)


class FinTransferExtractAnswer(AnswerBase):
    """Validated transfer extracted from an invoice."""

    transfer: MoneyTransfer


class FinTransferExecutionAnswer(AnswerBase):
    """Approval and execution result for one FinTS money transfer."""

    approved: bool
    hook_id: int | None = None
    transfer: MoneyTransfer | None = None
    response: dict[str, Any] = Field(default_factory=dict)
