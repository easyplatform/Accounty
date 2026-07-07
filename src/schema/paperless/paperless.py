"""Schema models for the paperless document upload workflow."""

from __future__ import annotations

from typing import List, Literal

from pydantic import Field

from src.paperless.client import Tag
from src.schema.output.output import AnswerBase


class DocumentClassification(AnswerBase):
    """LLM output for title, metadata, and direction of a document."""

    title: str = Field(
        description=(
            "A short meaningful document title, e.g. "
            "'Rechnung Randstad Consulting 05/2026'."
        ),
    )
    serial_number: str = Field(
        default="",
        description=(
            "The document serial number, e.g. the invoice number. "
            "Use an empty string when the document has none."
        ),
    )
    correspondent: str = Field(
        description=(
            "The correspondent of the document: the external company, "
            "organization, or person the document is from or addressed to, "
            "never the local owner organization itself. Use a short generic name without "
            "legal form or country, e.g. 'Google' instead of "
            "'Google Ireland Ltd.'. Reuse a name from the provided list of "
            "existing correspondents when it refers to the same company."
        ),
    )
    date: str = Field(
        description="The document date in ISO format YYYY-MM-DD.",
    )
    direction: Literal["Eingang", "Ausgang"] = Field(
        description=(
            "'Eingang' for a document we received from the correspondent. "
            "'Ausgang' for a document we sent out to the correspondent."
        ),
    )
    additional_tags: List[
        Literal[
            "Rechnung",
            "Steuer",
            "Gutschrift",
            "Bank",
            "Versicherung",
            "Vertrag",
            "Behörde",
            "Sonstige",
        ]
    ] = Field(
        default_factory=list,
        description=(
            "All additional tags that apply to the document. "
            "'Rechnung' for invoices. "
            "'Steuer' for tax-related documents. "
            "'Gutschrift' for credit notes. "
            "'Bank' for bank documents like account statements. "
            "'Versicherung' for insurance documents. "
            "'Vertrag' for contracts and contract changes like terminations. "
            "'Behörde' for official correspondence with authorities. "
            "'Sonstige' only when no other tag matches."
        ),
    )


class DocumentExtraction(DocumentClassification):
    """LLM output for scanned documents including the full content."""

    content: str = Field(
        description=(
            "The whole document content as markdown. "
            "Keep tables and document structure."
        ),
    )


class PaperlessExtractAnswer(AnswerBase):
    """Task result of the paperless extract node."""

    content: str
    title: str
    serial_number: str = ""
    correspondent: str = ""
    date: str
    tags: List[Tag]
    scanned: bool = False


class PaperlessUploadAnswer(AnswerBase):
    """Task result of the paperless upload node."""

    task_id: str
