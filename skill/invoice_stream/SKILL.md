---
name: invoice-stream
description: End-to-end incoming-invoice pipeline: receive PDFs from chat, email, or an input folder; upload them to Paperless; and place a copy in the configured filesystem archive.
version: 1.0.0
platforms: [linux]
metadata:
  hermes:
    tags: [invoices, paperless, filesystem, email, finance]
    category: accounty
required_environment_variables:
  - name: SPARK_API_BASE_URL
    prompt: Base URL of the Spark API
    required_for: Paperless uploads and lookups
  - name: SPARK_API_TOKEN
    prompt: Bearer token for the Spark API
    required_for: Paperless uploads and lookups
  - name: INVOICE_ARCHIVE_ROOT
    prompt: Root folder for the local invoice archive
    required_for: filesystem placement
---

# Invoice Stream

Handle incoming invoice PDFs from a user, mailbox, or input folder. The pipeline
uploads each PDF to Paperless for extraction and then stores a copy in a
structured filesystem archive.

## When to Use

- The user provides an incoming invoice PDF to file.
- A mailbox scan finds invoice-like PDF attachments.
- An input folder contains PDFs waiting for archive processing.

Not for: outgoing invoice generation from timesheets. Use `timesheet` or
`spark-invoice-create` for that workflow.

## Pipeline Steps

1. Receive or locate the PDF.
2. Upload the PDF through the `paperless` skill.
3. Read the extracted title, date, correspondent, tags, and document number.
4. Determine the target archive path from configured rules.
5. Copy the PDF into the archive using a stable, human-readable filename.
6. Report the Paperless document id and filesystem path.

## Filesystem Convention

Use a configurable archive root instead of hard-coded private paths:

```text
${INVOICE_ARCHIVE_ROOT}/incoming/<year>/<counterpart>/<month>_<description>.pdf
```

For outgoing invoices, use a separate outgoing path and do not mix them with
incoming supplier invoices.

## Email Source

When scanning mailboxes, use conservative filtering:

- Include invoice terms in relevant languages.
- Skip generic receipts and payment confirmations when they are not accounting
  invoices.
- Process only PDF attachments.
- Mark messages as handled only after upload and filesystem placement succeed.

## Pitfalls

- Duplicate PDFs can already exist in Paperless or the filesystem; report the
  duplicate instead of failing silently.
- If extraction cannot determine a date, use manual review before choosing a
  year/month folder.
- Unknown correspondents should be sanitized for filenames and reviewed later.
- Do not hard-code mailbox names, sender addresses, personal paths, or private
  archive URLs in the skill.

## Verification

After processing, verify both sides:

- The Paperless document can be found by title, document number, or
  correspondent.
- The copied PDF exists under `INVOICE_ARCHIVE_ROOT` and is non-empty.
