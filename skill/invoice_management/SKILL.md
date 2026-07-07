---
name: invoice-management
description: Manage an invoice tracking register: add entries, enforce invoice-number and tax rules, take snapshots before writes, and regenerate reports after changes.
version: 1.0.0
platforms: [linux]
metadata:
  hermes:
    tags: [invoices, reporting, register, finance]
    category: accounty
required_environment_variables:
  - name: INVOICE_REGISTER_ID
    prompt: Identifier of the invoice register, such as a spreadsheet id
    required_for: register access
  - name: INVOICE_REPORT_OUTPUT
    prompt: Path for generated invoice reports
    required_for: report generation
---

# Invoice Management

Manage the invoice register that tracks outgoing invoices, credit notes,
payment status, recipients, projects, taxes, and reporting totals. Treat the
register as accounting data: read carefully, snapshot before writes, and verify
after every change.

## When to Use

- A generated invoice must be added to the invoice register.
- A payment or credit note should update an existing row.
- The user asks for invoice totals or a generated report.
- Another workflow needs the next available invoice numbers.

Not for: creating invoice PDFs directly. Use `timesheet` and
`spark-invoice-create` for generation.

## Cardinal Rules

1. **Read first.** Inspect the live register before deciding where to write.
2. **Snapshot before writes.** Create a backup/export before any modification.
3. **Use explicit row/range updates.** Avoid appending into unexpected gaps.
4. **Preserve existing columns.** Do not overwrite or reorder data without a
   deliberate migration.
5. **Regenerate reports after writes.** Reports should reflect the live register.
6. **Verify the changed rows.** Read the range back after updating.

## Typical Columns

A practical invoice register may include:

- sequence number
- invoice id
- billing month and year
- net amount
- gross amount
- payment status
- recipient
- project
- consultant or worker
- tax amount
- tax applicability
- branch or cost center
- Paperless document id

## Adding a New Entry

1. Snapshot the register.
2. Determine the next row and invoice id.
3. Apply recipient/project/tax/branch rules from configuration.
4. Format numbers according to the register's locale.
5. Write the row with an explicit range update.
6. Regenerate reports.
7. Read back the written row and report summary.

## Payment Updates

When a Paperless document or bank transaction proves payment:

1. Match by invoice id first, then amount and date.
2. Update only the payment fields required by policy.
3. Link the Paperless document id when available.
4. Regenerate the report.

## Pitfalls

- Never guess invoice ids from gaps without checking existing rows.
- Do not auto-fill credit-note rows unless the workflow explicitly owns that
  numbering rule.
- Locale-specific number formatting matters; parse and write numbers carefully.
- Do not commit spreadsheet ids, private report URLs, customer names, or
  personal contact details in this public skill. Use environment variables and
  configuration files instead.

## Verification

After any write:

- Confirm the expected row changed and no neighboring rows changed.
- Confirm formulas or generated totals still look correct.
- Confirm the report was regenerated from the current register.
