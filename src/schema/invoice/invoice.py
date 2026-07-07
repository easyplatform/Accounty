"""Schema models for invoice template rendering."""

from __future__ import annotations

from datetime import date
from pathlib import PurePath
from typing import List

from pydantic import BaseModel, ConfigDict, Field, field_validator


class InvoiceLineItem(BaseModel):
    """Single invoice table row used by the Jinja invoice templates."""

    quantity: str | int | float = Field(
        description="Quantity rendered in the invoice line item table.",
        examples=["8", "7.5"],
    )
    unit: str = Field(
        description="Line item unit, e.g. hours, days, or pieces.",
        examples=["h"],
    )
    description: str = Field(
        description="Short description of the billed service or product.",
        examples=["Consulting services"],
    )
    price: str | int | float = Field(
        description="Price per unit as it should appear in the invoice.",
        examples=["120,00"],
    )
    sum: str | int | float = Field(
        description="Line item subtotal as it should appear in the invoice.",
        examples=["960,00"],
    )


class InvoiceTemplate(BaseModel):
    """Pydantic representation of the current invoice Jinja templates."""

    template_filename: str = Field(
        description=(
            "HTML template filename from the configured invoice template folder, for example "
            "'generic_invoice.html'."
        ),
        examples=["generic_invoice.html"],
    )
    invoice_number: str = Field(
        description="Invoice number shown in the title and invoice header.",
        examples=["RE-2026-001"],
    )
    invoice_date: date | str = Field(
        description="Invoice date shown in the invoice header.",
        examples=["2026-06-14"],
    )
    month: str = Field(
        description="Billing month rendered in the invoice description.",
        examples=["Mai"],
    )
    year: int | str = Field(
        description="Billing year rendered in the invoice description.",
        examples=[2026],
    )
    line_items: List[InvoiceLineItem] = Field(
        min_length=1,
        description="Invoice table rows.",
    )
    total: str | int | float = Field(
        description="Net total or grand total, depending on the selected template.",
        examples=["1.920,00"],
    )
    tax_rate: str | int | float = Field(
        default="",
        description="VAT rate for templates that render VAT.",
        examples=["19%"],
    )
    tax_amount: str | int | float = Field(
        default="",
        description="VAT amount for templates that render VAT.",
        examples=["364,80"],
    )
    grand_total: str | int | float = Field(
        default="",
        description="Gross total for templates that render VAT.",
        examples=["2.284,80"],
    )
    seller_name: str = Field(
        default="",
        description="Seller or issuer name rendered by generic invoice templates.",
    )
    seller_address_lines: List[str] = Field(
        default_factory=list,
        description="Seller address lines rendered by generic invoice templates.",
    )
    seller_contact: str = Field(
        default="",
        description="Seller contact line rendered by generic invoice templates.",
    )
    seller_footer_lines: List[str] = Field(
        default_factory=list,
        description="Legal, tax, and bank footer lines rendered by generic invoice templates.",
    )
    buyer_name: str = Field(
        default="",
        description="Buyer or customer name rendered by generic invoice templates.",
    )
    buyer_address_lines: List[str] = Field(
        default_factory=list,
        description="Buyer address lines rendered by generic invoice templates.",
    )
    buyer_customer_id: str = Field(
        default="",
        description="Optional customer id rendered by generic invoice templates.",
    )
    service_intro: str = Field(
        default="",
        description="Introductory invoice text rendered above line items.",
    )
    timesheet_note: str = Field(
        default="",
        description="Optional note about attached timesheets or supporting documents.",
    )
    payment_terms: str = Field(
        default="",
        description="Payment instructions rendered below line items.",
    )
    reverse_charge_note: str = Field(
        default="",
        description="Optional reverse charge or tax liability note.",
    )
    currency: str = Field(
        default="EUR",
        description="Currency label rendered by generic invoice templates.",
    )

    @field_validator("template_filename")
    @classmethod
    def validate_template_filename(cls, value: str) -> str:
        """Keep template selection constrained to local HTML filenames."""

        if not value.endswith(".html"):
            raise ValueError("template_filename must end with .html")

        path = PurePath(value)
        if path.name != value or value in {".", ".."}:
            raise ValueError("template_filename must be a filename, not a path")

        return value


class OutgoingInvoiceRowRequest(BaseModel):
    """Request body for creating one outgoing invoice ledger row."""

    model_config = ConfigDict(extra="allow")

    invoice_id: str | None = None
    billing_month: str | None = None
    billing_year: int | None = None
    net: str | int | float | None = None
    gross: str | int | float | None = None
    paid: bool | str | None = None
    recipient: str | None = None
    project: str | None = None
    consultant: str | None = None
    tax: str | int | float | None = None
    with_tax: bool | str | None = None
    branch: str | None = None
    paperless_id: int | None = None
