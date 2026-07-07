---
name: stirling-pdf
description: Process PDFs through a configured Stirling PDF API. Use for merge, split, extract pages, remove pages, rotate, compress, repair, OCR, watermark, password operations, PDF conversion, PDF/A conversion, metadata, and endpoint discovery.
version: 1.1.0
platforms: [linux]
metadata:
  hermes:
    tags: [pdf, documents, stirling, invoices]
    category: accounty
required_environment_variables:
  - name: STIRLING_PDF_BASE_URL
    prompt: Base URL of the Stirling PDF API
    help: Example: https://pdf-tools.example.com
    required_for: all requests
  - name: API_STIRLING_TOKEN
    prompt: API token for Stirling PDF
    help: Keep this value in the environment; never commit the token.
    required_for: authenticated requests
---

# Stirling PDF API

Use the configured Stirling PDF API for PDF operations that support Accounty
workflows, such as merging generated invoices with supporting timesheets,
repairing PDFs before upload, OCR for scanned documents, or compressing large
files before archiving.

## When to Use

- Merge invoice PDFs with supporting documents.
- Split or extract pages before archiving.
- OCR a scanned PDF before another workflow needs searchable text.
- Compress, repair, rotate, or convert PDFs for stable upload.

Not for: changing the original document in place unless the user explicitly
asks for that.

## Authentication

Read configuration from the environment. `STIRLING_PDF_BASE_URL` stores the API host, and `API_STIRLING_TOKEN` stores the API token. Keep the token outside the repository.

Use the token as an HTTP header:

```http
X-API-Key: ${API_STIRLING_TOKEN}
```

Some deployments may also accept bearer auth:

```http
Authorization: Bearer ${API_STIRLING_TOKEN}
```

Do not print the token in logs, examples with real values, or committed files.

## Minimal Merge Example

```bash
curl -sS -X POST "${STIRLING_PDF_BASE_URL}/api/v1/general/merge-pdfs" \
  -H "X-API-Key: ${API_STIRLING_TOKEN}" \
  -F "fileInput=@/path/to/invoice.pdf" \
  -F "fileInput=@/path/to/timesheet.pdf" \
  -o "/path/to/invoice-with-timesheet.pdf"
```

After the call, verify that the output file exists and is non-empty.

## Input Handling

Normalize inputs to local files before calling the API:

- Local path: verify it exists and is non-empty.
- URL: download to a temporary file first.
- Base64: decode to a temporary file first.
- Multiple files: preserve the user-provided order.

## Output Handling

Write results to a new file. When the user does not provide a path, choose a
safe output path near the first input or under a temporary work directory. Use a
clear suffix such as `-merged.pdf`, `-ocr.pdf`, or `-compressed.pdf`.

## Endpoint Discovery

Stirling PDF endpoint names can vary by version. If an endpoint returns `404`,
`405`, or validation errors, inspect the live OpenAPI schema:

```bash
curl -sS \
  -H "X-API-Key: ${API_STIRLING_TOKEN}" \
  "${STIRLING_PDF_BASE_URL}/v3/api-docs"
```

Prefer the live schema over hard-coded examples when they differ.

## Pitfalls

- Never overwrite originals by default.
- Treat PDFs as sensitive data and send them only to the configured API host.
- An empty output file is a failed request; check HTTP status and endpoint
  schema before continuing.
- For invoice workflows, keep the invoice first and append supporting evidence
  after it unless the user requests another order.

## Verification

Confirm the output PDF exists, is non-empty, and opens or passes a basic PDF
metadata check before using it in a later archive or email workflow.
