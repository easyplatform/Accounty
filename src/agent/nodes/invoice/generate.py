"""Workflow node for building and rendering invoices from extracted timesheet data."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re

from src.agent.base.node import BaseTaskNode
from src.agent.constants.constants import NodeName, TaskName
from src.helper.register import get_config_value, register_config
from src.invoice_renderer import TemplateManager
from src.schema.agent.agent_state import InvoiceAgentState
from src.schema.invoice import InvoiceLineItem, InvoiceTemplate
from src.schema.output.output import (
    InvoiceGenerationAnswer,
    InvoiceLineSummary,
    InvoiceSummary,
    InvoiceTimesheetExtraction,
    InvoiceTimesheetLine,
)


class InvoiceGenerateNode(BaseTaskNode[InvoiceAgentState]):
    """Translate extracted timesheet lines into invoice PDFs."""

    GERMAN_MONTHS = {
        1: "Januar",
        2: "Februar",
        3: "Maerz",
        4: "April",
        5: "Mai",
        6: "Juni",
        7: "Juli",
        8: "August",
        9: "September",
        10: "Oktober",
        11: "November",
        12: "Dezember",
    }
    DEFAULT_TEMPLATE_FILENAME = "generic_invoice.html"

    def run(self, state: InvoiceAgentState) -> dict:
        extraction = self._get_extraction(state=state)
        invoices = self._build_invoices(state=state, extraction=extraction)
        pdf_paths = self._render_pdfs(invoices=invoices, output_dir=state.output_dir)
        summaries = self._build_summaries(invoices=invoices, pdf_paths=pdf_paths)

        task = self.get_task_state(state=state)
        task.result = InvoiceGenerationAnswer(
            invoices=invoices,
            pdf_paths=pdf_paths,
            summaries=summaries,
        )

        update = self.update_task_state(state=state, task_state=task)
        update["invoices"] = invoices
        update["invoice_pdfs"] = pdf_paths
        update["invoice_summaries"] = summaries
        update["result"] = self._format_result(summaries=summaries)

        return update

    def _get_extraction(self, state: InvoiceAgentState) -> InvoiceTimesheetExtraction:
        result = None

        if TaskName.INVOICE_EXTRACT in state.tasks:
            result = state.tasks[TaskName.INVOICE_EXTRACT].result

        if not isinstance(result, InvoiceTimesheetExtraction):
            raise ValueError("Invoice extraction result missing")

        return result

    def _build_invoices(
        self,
        state: InvoiceAgentState,
        extraction: InvoiceTimesheetExtraction,
    ) -> list[InvoiceTemplate]:
        grouped_lines = self._group_lines_by_template(lines=extraction.lines)

        if len(grouped_lines) > len(state.next_invoice_numbers):
            raise ValueError("Not enough invoice numbers for extracted invoice templates")

        invoices = []
        for index, template_key in enumerate(grouped_lines):
            invoices.append(
                self._build_invoice(
                    invoice_number=state.next_invoice_numbers[index],
                    invoice_date=state.invoice_date or date.today().isoformat(),
                    template_key=template_key,
                    lines=grouped_lines[template_key],
                    month=extraction.billing_month or self.GERMAN_MONTHS[date.today().month],
                    year=extraction.billing_year or date.today().year,
                )
            )

        return invoices

    def _group_lines_by_template(
        self,
        lines: list[InvoiceTimesheetLine],
    ) -> dict[str, list[InvoiceTimesheetLine]]:
        grouped_lines = defaultdict(list)

        for line in lines:
            grouped_lines[line.invoice_template].append(line)

        return dict(grouped_lines)

    def _build_invoice(
        self,
        invoice_number: str,
        invoice_date: str,
        template_key: str,
        lines: list[InvoiceTimesheetLine],
        month: str,
        year: int,
    ) -> InvoiceTemplate:
        line_items = []
        total = Decimal("0")
        rates = self._get_rates()
        descriptions = self._get_descriptions()

        for consultant, hours in self._sum_hours_by_consultant(lines=lines).items():
            rate = rates.get(consultant)

            if rate is None:
                raise ValueError(
                    f"No invoice rate configured for consultant '{consultant}'. "
                    "Set INVOICE_RATES in .env."
                )

            line_sum = (hours * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            total += line_sum

            line_items.append(
                InvoiceLineItem(
                    quantity=self._format_quantity(hours),
                    unit="Stunde",
                    description=descriptions.get(consultant, consultant),
                    price=self._format_money(rate),
                    sum=self._format_money(line_sum),
                )
            )

        invoice_data = {
            "template_filename": self._get_template_filename(template_key),
            "invoice_number": invoice_number,
            "invoice_date": invoice_date,
            "month": month,
            "year": year,
            "line_items": line_items,
            "total": self._format_money(total),
            **self._get_invoice_context(template_key),
        }

        tax_rate = self._get_tax_rate(template_key)
        if tax_rate:
            tax_amount = (total * self._parse_tax_rate(tax_rate)).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
            invoice_data.update(
                {
                    "tax_rate": tax_rate,
                    "tax_amount": self._format_money(tax_amount),
                    "grand_total": self._format_money(total + tax_amount),
                }
            )
        else:
            invoice_data["grand_total"] = self._format_money(total)

        return InvoiceTemplate(**invoice_data)

    def _sum_hours_by_consultant(
        self,
        lines: list[InvoiceTimesheetLine],
    ) -> dict[str, Decimal]:
        summed_hours: dict[str, Decimal] = {}

        for line in lines:
            summed_hours[line.consultant] = summed_hours.get(
                line.consultant,
                Decimal("0"),
            ) + Decimal(str(line.hours))

        return summed_hours

    def _render_pdfs(self, invoices: list[InvoiceTemplate], output_dir: str) -> list[str]:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        manager = TemplateManager()
        pdf_paths = []

        for invoice in invoices:
            template_name = Path(invoice.template_filename).stem
            filename = (
                f"{self._safe_filename(invoice.invoice_number)}_"
                f"{self._safe_filename(template_name)}_"
                f"{self._safe_filename(str(invoice.month))}.pdf"
            )
            pdf_path = manager.render_pdf(invoice=invoice, output_path=output_path / filename)
            pdf_paths.append(str(pdf_path))

        return pdf_paths

    def _build_summaries(
        self,
        invoices: list[InvoiceTemplate],
        pdf_paths: list[str],
    ) -> list[InvoiceSummary]:
        summaries = []

        for invoice, pdf_path in zip(invoices, pdf_paths):
            line_summaries = [
                InvoiceLineSummary(
                    consultant=self._get_consultant_from_description(item.description),
                    hours=str(item.quantity),
                    hourly_rate=str(item.price),
                    amount=str(item.sum),
                )
                for item in invoice.line_items
            ]
            consultants = sorted({line.consultant for line in line_summaries})

            summaries.append(
                InvoiceSummary(
                    invoice_number=invoice.invoice_number,
                    template_filename=invoice.template_filename,
                    invoice_date=str(invoice.invoice_date),
                    billing_month=str(invoice.month),
                    billing_year=str(invoice.year),
                    consultants=consultants,
                    line_items=line_summaries,
                    total=str(invoice.total),
                    tax_rate=str(invoice.tax_rate),
                    tax_amount=str(invoice.tax_amount),
                    grand_total=str(invoice.grand_total or invoice.total),
                    pdf_path=pdf_path,
                )
            )

        return summaries

    def _format_result(self, summaries: list[InvoiceSummary]) -> str:
        result_lines = []

        for summary in summaries:
            result_lines.extend(
                [
                    f"Invoice {summary.invoice_number}",
                    f"- Template: {summary.template_filename}",
                    f"- Date: {summary.invoice_date}",
                    f"- Billing month: {summary.billing_month}",
                    f"- Billing year: {summary.billing_year}",
                    f"- Period: {summary.billing_month} {summary.billing_year}",
                    f"- Consultants: {', '.join(summary.consultants)}",
                ]
            )

            for line in summary.line_items:
                result_lines.append(
                    "- Line: "
                    f"{line.consultant}, {line.hours} h, "
                    f"{line.hourly_rate} EUR/h, {line.amount} EUR"
                )

            result_lines.extend(
                [
                    f"- Total: {summary.total} EUR",
                    f"- Tax rate: {summary.tax_rate or '0% / reverse charge'}",
                    f"- Tax amount: {summary.tax_amount or '0,00'} EUR",
                    f"- Grand total: {summary.grand_total} EUR",
                    f"- PDF: {summary.pdf_path}",
                    "",
                ]
            )

        return "\n".join(result_lines).strip()

    def _get_consultant_from_description(self, description: str) -> str:
        descriptions = self._get_descriptions()
        for consultant, configured_description in descriptions.items():
            if configured_description and configured_description.lower() == description.lower():
                return consultant
            if consultant.lower() in description.lower():
                return consultant

        return description

    def _get_rates(self) -> dict[str, Decimal]:
        rates = {
            key: Decimal(value.replace(",", "."))
            for key, value in self._get_mapping("INVOICE_RATES").items()
        }

        if not rates:
            raise ValueError(
                "No invoice rates configured. Set INVOICE_RATES in .env, "
                "for example: consultant_a=<hourly-rate>;consultant_b=<hourly-rate>."
            )

        return rates

    def _get_descriptions(self) -> dict[str, str]:
        return self._get_mapping("INVOICE_DESCRIPTIONS")

    def _get_template_filename(self, template_key: str) -> str:
        configured = self._get_mapping("INVOICE_TEMPLATE_FILENAMES").get(template_key)
        if configured:
            return configured

        return (
            self._get_config_value("INVOICE_DEFAULT_TEMPLATE_FILENAME")
            or self.DEFAULT_TEMPLATE_FILENAME
        )

    def _get_tax_rate(self, template_key: str) -> str:
        return (
            self._get_mapping("INVOICE_TEMPLATE_TAX_RATES").get(template_key)
            or self._get_template_config_value(template_key, "INVOICE_TAX_RATE")
            or self._get_config_value("INVOICE_DEFAULT_TAX_RATE")
            or ""
        )

    def _get_invoice_context(self, template_key: str) -> dict[str, object]:
        return {
            "seller_name": self._get_config_value("INVOICE_SELLER_NAME") or "",
            "seller_address_lines": self._get_config_lines("INVOICE_SELLER_ADDRESS_LINES"),
            "seller_contact": self._get_config_value("INVOICE_SELLER_CONTACT") or "",
            "seller_footer_lines": self._get_config_lines("INVOICE_SELLER_FOOTER_LINES"),
            "buyer_name": self._get_template_config_value(template_key, "INVOICE_BUYER_NAME"),
            "buyer_address_lines": self._get_template_config_lines(
                template_key,
                "INVOICE_BUYER_ADDRESS_LINES",
            ),
            "buyer_customer_id": self._get_template_config_value(
                template_key,
                "INVOICE_BUYER_CUSTOMER_ID",
            ),
            "service_intro": self._get_template_config_value(
                template_key,
                "INVOICE_SERVICE_INTRO",
            ),
            "timesheet_note": self._get_template_config_value(
                template_key,
                "INVOICE_TIMESHEET_NOTE",
            ),
            "payment_terms": self._get_template_config_value(
                template_key,
                "INVOICE_PAYMENT_TERMS",
            ),
            "reverse_charge_note": self._get_template_config_value(
                template_key,
                "INVOICE_REVERSE_CHARGE_NOTE",
            ),
            "currency": self._get_config_value("INVOICE_CURRENCY") or "EUR",
        }

    def _get_template_config_value(self, template_key: str, key: str) -> str:
        specific_key = f"{key}_{self._config_suffix(template_key)}"
        return self._get_config_value(specific_key) or self._get_config_value(key) or ""

    def _get_config_lines(self, key: str) -> list[str]:
        return self._split_config_lines(self._get_config_value(key) or "")

    def _get_template_config_lines(self, template_key: str, key: str) -> list[str]:
        return self._split_config_lines(self._get_template_config_value(template_key, key))

    def _get_mapping(self, key: str) -> dict[str, str]:
        raw = self._get_config_value(key)
        if not raw:
            return {}

        mapping = {}
        for item in re.split(r"[;\n]+", raw):
            if not item.strip():
                continue
            if "=" not in item:
                raise ValueError(
                    f"{key} entries must use key=value format separated by semicolons."
                )
            entry_key, entry_value = item.split("=", 1)
            mapping[entry_key.strip()] = entry_value.strip()

        return mapping

    def _get_config_value(self, key: str) -> str | None:
        try:
            return get_config_value(key)
        except RuntimeError:
            register_config()
            return get_config_value(key)

    def _split_config_lines(self, value: str) -> list[str]:
        return [item.strip() for item in value.split("|") if item.strip()]

    def _config_suffix(self, value: str) -> str:
        suffix = re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_").upper()
        return suffix or "GENERIC"

    def _parse_tax_rate(self, value: str) -> Decimal:
        text = str(value).strip().replace("%", "").replace(",", ".")
        rate = Decimal(text)
        if rate > 1:
            return rate / Decimal("100")
        return rate

    def _format_money(self, value: Decimal) -> str:
        formatted = f"{value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,.2f}"
        return formatted.replace(",", "X").replace(".", ",").replace("X", ".")

    def _format_quantity(self, value: Decimal) -> str:
        normalized = value.normalize()
        text = format(normalized, "f")
        return text.replace(".", ",")

    def _safe_filename(self, value: str) -> str:
        return re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("_") or "invoice"

    def get_node_name(self) -> NodeName:
        return NodeName.INVOICE_GENERATE

    def get_task_name(self) -> TaskName:
        return TaskName.INVOICE_GENERATE

    def get_task_description(self) -> str:
        return "Build invoice data from extracted timesheet lines and render PDFs"
