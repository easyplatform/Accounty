---
name: paperless
description: Archive PDF documents in a Spark/Paperless document archive and search or read archived documents through a simple HTTP API. Use when the user wants to upload, file, find, list, or read invoices and other PDF documents.
version: 2.1.0
platforms: [linux]
metadata:
  hermes:
    tags: [paperless, documents, archive, invoices]
    category: accounty
required_environment_variables:
  - name: SPARK_API_BASE_URL
    prompt: Base URL of the Spark API
    help: Example: https://your-spark-api.example.com
    required_for: all requests
  - name: SPARK_API_TOKEN
    prompt: Bearer token for the Spark API
    help: Keep this value in the environment; never commit the token.
    required_for: all requests
---

# Paperless Document Archive

Archive PDF documents and search or read archived documents through the Spark
Paperless API. The API hides the extraction workflow: uploads classify the
PDF, extract title/date/correspondent/tags/document number, and then store the
original document in Paperless.

## When to Use

- The user provides a PDF that should be archived or filed.
- The user asks to find an invoice, credit note, contract, bank document, or
  other archived PDF.
- Another workflow needs the content or document number for a known Paperless
  document id.

Not for: non-PDF files, destructive archive changes, or editing/deleting
Paperless records.

## Procedure

### Upload a document

```bash
curl -sS -X POST \
  -H "Authorization: Bearer ${SPARK_API_TOKEN}" \
  -F "document=@/path/to/document.pdf" \
  "${SPARK_API_BASE_URL}/paperless/upload_document"
```

Success returns JSON with `ok: true` plus a task id or duplicate document id.
Report the title, correspondent, tags, date, and document id when available.

### Search documents

```bash
curl -sS \
  -H "Authorization: Bearer ${SPARK_API_TOKEN}" \
  "${SPARK_API_BASE_URL}/paperless/search_document?query=invoice&tag=Rechnung&limit=10"
```

Parameters:

- `query`: optional full-text search string.
- `tag`: optional, repeatable tag name.
- `limit`: maximum results, default 25.

### Get one document

```bash
curl -sS \
  -H "Authorization: Bearer ${SPARK_API_TOKEN}" \
  "${SPARK_API_BASE_URL}/paperless/get_document/123"
```

The response includes the document summary, document number when available, and
extracted text content.

## Output Handling

When reporting a document, include enough information for a human to verify it:

- Paperless document id
- title
- correspondent
- document date
- tags
- document number when present

If the deployment has a public Paperless web URL, build a clickable link only
from configured environment data. Do not hard-code private archive hostnames in
this skill.

## Pitfalls

- Only PDF documents are accepted for upload.
- Duplicate PDFs may return a duplicate document id instead of a new task id.
- Large document content can be long; summarize it instead of pasting it fully.
- Unknown tags should fail clearly rather than broadening the search silently.
- Do not print `SPARK_API_TOKEN` in logs or examples.

## Verification

After an upload, search for the reported title, document number, or
correspondent and confirm the document appears in the results.
