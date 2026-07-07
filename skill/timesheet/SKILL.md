---
name: timesheet
description: Create outgoing invoices from signed timesheet PDFs through the Spark /invoice/create API, then gate validation, archiving, sheet updates, and emailing behind explicit human approval.
version: 1.0.0
platforms: [linux]
metadata:
  hermes:
    tags: [invoices, timesheet, approval, finance]
    category: accounty
required_environment_variables:
  - name: SPARK_API_BASE_URL
    prompt: Base URL of the Spark API
    required_for: invoice generation
  - name: SPARK_API_TOKEN
    prompt: Bearer token for the Spark API
    required_for: invoice generation
---

# Timesheet → Outgoing Invoice Workflow

Create outgoing invoice drafts from a signed timesheet PDF. This workflow is
intentionally gated: generated invoices must be reviewed before any sheet,
archive, Paperless, or email action happens.

## When to Use

- The user provides a signed timesheet PDF and asks to create outgoing invoices.
- The workflow needs generated invoice PDFs as drafts for review.
- A later step should merge invoice PDFs with supporting timesheet evidence.

Not for: incoming supplier invoices or unattended email sending.

## Flow

1. Receive the signed timesheet PDF.
2. Determine the next approved invoice numbers using the invoice register or a
   user-provided value.
3. Call `spark-invoice-create` to generate invoice PDFs.
4. Extract the ZIP to a review folder.
5. Merge each generated invoice PDF with the source timesheet PDF when evidence
   bundling is required. Keep originals unchanged.
6. Stop and ask the user to validate the generated or merged PDFs.
7. Only after explicit approval: update invoice tracking, upload/archive PDFs,
   and prepare any email draft.
8. Stop again before sending email. Send only after explicit send approval.

## Approval Gates

| Gate | Required approval |
|---|---|
| Generated PDFs | User confirms invoice PDFs are correct. |
| Sheet/Paperless/archive | User approves operational write actions. |
| Email send | User approves recipient, subject, body, and attachments. |

## Variable Invoice Counts

A timesheet can produce one invoice or multiple invoices. Always inspect the ZIP
and metadata before assuming how many PDFs exist. If only one invoice is
created, archive and email only that invoice.

## Pitfalls

- Do not update ledgers or archives before validation.
- Do not use the incoming-invoice stream for outgoing invoice drafts unless the
  archive path is explicitly configured for outgoing documents.
- Do not email drafts automatically.
- Do not include private customer names, email addresses, phone numbers, or
  signature details in this public skill. Keep templates configurable.
- If the API fails, report the exact error and stop.

## Verification

Before leaving the workflow, confirm which stage is complete:

- Draft PDFs generated.
- Merged evidence PDFs created, if required.
- User approved PDFs.
- Sheet/Paperless/archive completed, if approved.
- Email sent, only if separately approved.
