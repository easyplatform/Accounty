---
title: "Invoice Creation Agent"
description: "A timesheet-to-invoice subagent that extracts billable work, renders invoice PDFs, and returns them as a ZIP archive."
---

# Invoice Creation Agent

The invoice creation agent converts a signed timesheet PDF into one or more invoice PDFs. It extracts billable lines from the timesheet, groups those lines by invoice template, applies configured rates and invoice context, renders the invoices through local HTML templates, and returns the generated PDFs as a ZIP file.

This agent is the bridge between signed delivery evidence and outgoing accounting documents. It should produce deterministic invoices from explicit configuration and extracted timesheet facts. It should not guess rates, invent customer data, or silently skip ambiguous billable lines.

## Mermaid Overview

Hermes Agent submits the signed timesheet and invoice numbers to the Spark API. The API runs the invoice creation agent and returns a ZIP with the generated invoice PDFs.

```mermaid
flowchart TB
    subgraph Harness["Hermes Agent Harness"]
        H["Hermes Agent<br/>sends timesheet + invoice numbers"]
    end

    subgraph API["Spark API Zoo"]
        A["POST /invoice/create"]
    end

    subgraph Agent["Invoice Creation Agent"]
        S1["Validate signed timesheet PDF"]
        S2["Extract billable lines"]
        S3["Apply rates and templates"]
        S4["Render invoice PDFs"]
        S5["Package ZIP archive"]
    end

    H --> A
    A --> S1
    S1 --> S2
    S2 --> S3
    S3 --> S4
    S4 --> S5
    S5 --> A
    A -- "invoice PDFs as ZIP" --> H
```

## Primary Responsibility

The agent currently maps to the endpoint:

- `POST /invoice/create`

Related invoice endpoints are:

- `GET /invoice/next-numbers`
- `POST /invoice/create-row`
- `POST /invoice/assign-paperless-document`

The creation endpoint accepts a timesheet PDF plus two invoice numbers. It returns `application/zip` with generated PDFs and an `invoice_result.json` summary.

The workflow is:

```text
timesheet PDF -> LLM extraction -> group lines by template -> apply rates/context -> render HTML -> generate PDF -> ZIP archive
```

## Inputs

The main API input is multipart form data:

- `inputfile`: signed timesheet PDF.
- `invoice_number_1`: first invoice number to use.
- `invoice_number_2`: second invoice number to use.

The current state model requires exactly two invoice numbers:

```json
{
  "user_query": "Create invoice PDFs from the uploaded timesheet.",
  "document_path": "/tmp/spark_invoice_x/timesheet.pdf",
  "next_invoice_numbers": ["INV000001", "INV000002"],
  "output_dir": "/tmp/spark_invoice_x/output"
}
```

Only `.pdf` files are accepted. Empty PDFs are rejected before the agent runs.

## Configuration

The generation node depends on invoice configuration in `.env`.

Core configuration:

- `INVOICE_RATES`: semicolon-separated consultant-to-rate mapping.
- `INVOICE_DESCRIPTIONS`: optional consultant-to-description mapping.
- `INVOICE_TEMPLATE_FILENAMES`: optional template-key-to-filename mapping.
- `INVOICE_DEFAULT_TEMPLATE_FILENAME`: fallback template, defaulting to `generic_invoice.html`.
- `INVOICE_TEMPLATE_TAX_RATES`: optional template-key-to-tax-rate mapping.
- `INVOICE_DEFAULT_TAX_RATE`: fallback tax rate.

Invoice context:

- `INVOICE_SELLER_NAME`
- `INVOICE_SELLER_ADDRESS_LINES`
- `INVOICE_SELLER_CONTACT`
- `INVOICE_SELLER_FOOTER_LINES`
- `INVOICE_BUYER_NAME`
- `INVOICE_BUYER_ADDRESS_LINES`
- `INVOICE_BUYER_CUSTOMER_ID`
- `INVOICE_SERVICE_INTRO`
- `INVOICE_TIMESHEET_NOTE`
- `INVOICE_PAYMENT_TERMS`
- `INVOICE_REVERSE_CHARGE_NOTE`

Extraction guidance:

- `INVOICE_TEMPLATE_HINTS`
- `INVOICE_CONSULTANT_HINTS`

The agent should treat missing rates as a hard error. A missing rate means the invoice total cannot be trusted.

## Extraction Contract

The extraction node returns an `InvoiceTimesheetExtraction`:

- `billing_month`: month from the timesheet, for example `Juni`.
- `billing_year`: year from the timesheet.
- `lines`: one or more billable lines.

Each `InvoiceTimesheetLine` contains:

- `invoice_template`: template key derived from the timesheet and configured hints.
- `consultant`: consultant key or name that must match `INVOICE_RATES`.
- `hours`: positive billable hours.

Example:

```json
{
  "billing_month": "Juni",
  "billing_year": 2026,
  "lines": [
    {
      "invoice_template": "generic",
      "consultant": "consultant_a",
      "hours": 32.5
    }
  ]
}
```

The extraction node must preserve what is visible in the timesheet. It can use hints to map visible customer or branch information to template keys, but it should not invent a consultant or billing period.

## Generation Contract

The generation node groups extracted lines by `invoice_template`. Each group becomes one invoice. The number of groups must not exceed the number of supplied invoice numbers.

For each line:

1. Read `hours` from the extracted line.
2. Look up the consultant hourly rate in `INVOICE_RATES`.
3. Look up the optional invoice line description in `INVOICE_DESCRIPTIONS`.
4. Calculate line sum as `hours * rate`, rounded to two decimals.
5. Add a rendered `InvoiceLineItem`.

For each invoice:

1. Select the template filename.
2. Set invoice number, date, billing month, and billing year.
3. Add seller, buyer, payment, and footer context.
4. Calculate net total.
5. Apply tax rate when configured.
6. Render the HTML template through `TemplateManager`.
7. Generate a PDF through the configured PDF renderer.

## Output ZIP

The API response is a ZIP archive. It contains:

- One generated PDF per invoice template group.
- `invoice_result.json`, containing a human-readable result and structured summaries.

The API sets:

```text
Content-Type: application/zip
Content-Disposition: attachment; filename="invoices.zip"
```

The PDF filename includes:

- Invoice number.
- Template filename stem.
- Billing month.

Example:

```text
INV000001_generic_invoice_Juni.pdf
```

## Invoice Summary

Each generated invoice summary includes:

- `invoice_number`
- `template_filename`
- `invoice_date`
- `billing_month`
- `billing_year`
- `consultants`
- `line_items`
- `total`
- `tax_rate`
- `tax_amount`
- `grand_total`
- `pdf_path`

This summary is used for API diagnostics, ZIP metadata, and follow-up ledger creation.

## Ledger Integration

The creation endpoint renders PDFs but does not automatically create ledger rows in `outgoing_invoices`. Ledger rows are managed by `OutgoingInvoiceStore` through:

- `POST /invoice/create-row`
- `OutgoingInvoiceStore.add_invoice()`
- `OutgoingInvoiceStore.add_invoice_lines()`

Each outgoing invoice or credit-note row can store:

- `invoice_id`
- `billing_month`
- `billing_year`
- `net`
- `gross`
- `paid`
- `recipient`
- `project`
- `consultant`
- `tax`
- `with_tax`
- `branch`
- `paperless_id`

After the generated invoice PDF is uploaded to Paperless, `POST /invoice/assign-paperless-document` can link every row for that `invoice_id` to the Paperless document id.

## Failure Modes

The agent should report these failures with the active stage:

- Non-PDF upload: HTTP 400.
- Empty PDF: HTTP 400 with filename context.
- LLM cannot extract at least one billable line: task failure.
- More template groups than supplied invoice numbers: hard error.
- Consultant does not exist in `INVOICE_RATES`: hard error.
- Template filename is invalid or unknown: hard error.
- PDF renderer dependency missing: hard error.
- Generated PDF path missing before ZIP creation: HTTP 500 with task context.

The API already records stage information such as `validate upload`, `save uploaded timesheet`, `run invoice agent`, and `build invoice zip`.

## Implementation Notes For The Subagent

Recommended files to use or extend:

- `src/api/invoice.py` for endpoint orchestration and ZIP handling.
- `src/agent/workflows/invoice.py` for graph wiring.
- `src/agent/nodes/invoice/extract.py` for timesheet extraction.
- `src/agent/nodes/invoice/generate.py` for invoice construction and PDF rendering.
- `src/schema/output/output.py` for extraction and summary models.
- `src/schema/invoice/invoice.py` for template data models.
- `src/database/invoice.py` for outgoing invoice ledger storage.
- `src/invoice_renderer/template_manager.py` for HTML/PDF rendering.

Keep generation deterministic. The LLM should only extract facts and classify template/consultant keys. Money calculation, tax calculation, filenames, and rendering should stay in normal Python code.

## Acceptance Criteria

- A valid signed timesheet PDF produces at least one invoice PDF in the ZIP.
- The ZIP always contains `invoice_result.json`.
- Rejected uploads include clear stage and file context.
- The agent fails if a consultant rate is missing.
- Multiple template keys produce multiple invoice PDFs using the supplied invoice numbers in order.
- Invoice summaries match the generated PDFs and include totals, tax, and line details.
