---
name: spark-invoice-create
description: Send a timesheet PDF to the Spark API /invoice/create endpoint with supplied invoice numbers, save the returned ZIP, and extract generated invoice files for review.
version: 1.0.0
platforms: [linux]
metadata:
  hermes:
    tags: [invoices, spark, api, timesheet]
    category: accounty
required_environment_variables:
  - name: SPARK_API_BASE_URL
    prompt: Base URL of the Spark API
    required_for: calling /invoice/create
  - name: SPARK_API_TOKEN
    prompt: Bearer token for the Spark API
    required_for: calling /invoice/create
---

# Spark Invoice Create

Call the Spark `/invoice/create` endpoint to generate outgoing invoice PDFs from
a signed timesheet PDF. The API returns a ZIP archive with generated PDFs and
metadata such as `invoice_result.json`.

## When to Use

- The user has a timesheet PDF and approved invoice numbers.
- Another workflow has already determined the invoice numbers to use.
- The next step is to generate draft invoice PDFs for human review.

Not for: archiving or emailing the generated PDFs. Those happen only after
explicit validation.

## Endpoint

```text
POST ${SPARK_API_BASE_URL}/invoice/create
Authorization: Bearer ${SPARK_API_TOKEN}
Content-Type: multipart/form-data

Fields:
  inputfile          — timesheet PDF
  invoice_number_1   — first invoice number
  invoice_number_2   — second invoice number
```

Response:

```text
Content-Type: application/zip
```

The ZIP should contain generated invoice PDFs and an `invoice_result.json`
summary when available.

## Procedure

1. Verify that the input file exists, is non-empty, and is a PDF.
2. Verify that invoice numbers are supplied by an approved source.
3. POST multipart form data to `/invoice/create`.
4. Save the response ZIP to a temporary or staging folder.
5. Extract the ZIP to a review folder.
6. List generated PDFs and metadata for the user.
7. Stop for human validation before any archive, sheet, or email step.

## Pitfalls

- The endpoint can take several minutes; use a long timeout.
- Do not guess invoice numbers. They must come from the approved invoice-number
  procedure or user input.
- The ZIP may contain one or more invoice PDFs; inspect the metadata rather than
  assuming a fixed count.
- A server error means the invoices were not proven generated. Do not invent
  placeholder PDFs or metadata.
- Do not print `SPARK_API_TOKEN` in command output.

## Verification

After extraction, confirm:

- The ZIP file is non-empty.
- At least one generated invoice PDF exists.
- `invoice_result.json`, if present, matches the generated PDFs and invoice
  numbers.
