---
title: "Paperless Upload Agent"
description: "A document-ingestion subagent that uploads PDFs to Paperless, extracts document metadata, and preserves searchable content."
---

# Paperless Upload Agent

The Paperless upload agent is the document-ingestion worker for Spark. It accepts one PDF, extracts the document content and accounting metadata, uploads the original file to Paperless, and patches the archive entry with searchable markdown content and a document number when available.

This agent turns loose PDF files into structured archive records. It should be used for incoming invoices, outgoing invoices, credit notes, contracts, insurance letters, bank documents, tax documents, and official correspondence.

## Mermaid Overview

Hermes Agent sends a PDF to the Spark API. The API calls the Paperless upload agent, which extracts metadata, archives the document, and returns the Paperless task or duplicate document result.

```mermaid
flowchart TB
    subgraph Harness["Hermes Agent Harness"]
        H["Hermes Agent<br/>sends PDF document"]
    end

    subgraph API["Spark API Zoo"]
        A["POST /paperless/upload_document"]
    end

    subgraph Agent["Paperless Upload Agent"]
        S1["Validate PDF upload"]
        S2["Extract content and metadata"]
        S3["Resolve correspondent and tags"]
        S4["Upload and patch document"]
    end

    subgraph Systems["External Systems"]
        P["Paperless API"]
    end

    H --> A
    A --> S1
    S1 --> S2
    S2 --> S3
    S3 --> S4
    S4 --> P
    P --> S4
    S4 --> A
    A -- "task_id or duplicate document_id" --> H
```

## Primary Responsibility

The agent owns one workflow: receive a PDF and archive it in Paperless with useful metadata.

It currently maps to the FastAPI endpoint:

- `POST /paperless/upload_document`

The implementation uses `PaperlessAgent`, `PaperlessExtractNode`, and `PaperlessUploadNode`.

The workflow is:

```text
PDF upload -> local temp file -> content extraction -> metadata classification -> correspondent resolution -> Paperless upload -> content/custom-field patch
```

## Inputs

The API input is multipart form data:

- `document`: uploaded PDF file.

Only `.pdf` files are accepted. The API validates the extension before the agent runs.

Required configuration:

- `PAPERLESS_BASE_URL`
- `PAPERLESS_API_TOKEN`
- LLM provider configuration used by the extraction node.
- `PROMPT_FOLDER`, because the extraction prompts are loaded from markdown prompt files.

The agent state contains:

```json
{
  "user_query": "Upload the document to paperless.",
  "document_path": "/tmp/spark_paperless_x/document.pdf"
}
```

## Outputs

On a successful new upload, the endpoint returns:

```json
{
  "ok": true,
  "message": "Uploaded 'Rechnung Example 05/2026' to paperless (...)",
  "task_id": "..."
}
```

If Paperless reports a duplicate document and the duplicate id can be extracted, the API still returns `ok: true` with duplicate context:

```json
{
  "ok": true,
  "duplicate": true,
  "document_id": 123,
  "message": "Document already exists in paperless.",
  "errors": []
}
```

If the workflow fails for another reason, the response includes `ok: false`, the agent message, and task evaluation errors.

## Extraction Contract

The extraction node returns a `PaperlessExtractAnswer` with:

- `content`: full document content as markdown.
- `title`: short, meaningful document title.
- `serial_number`: invoice number, credit-note number, contract number, or empty string.
- `correspondent`: external company, organization, or person.
- `date`: document date in `YYYY-MM-DD`.
- `tags`: Paperless tag enum values.
- `scanned`: `true` when the file had too little embedded text and was processed as scanned.

The agent must not invent metadata. If a serial number is absent, it should return an empty string. If a correspondent is unclear, it should choose the most defensible external party visible in the document rather than the local owner organization.

## Text PDF vs Scanned PDF

The extraction node first checks whether the PDF has a usable text layer.

If the extracted text length is at least the configured threshold, the node:

1. Converts the PDF to markdown using `pymupdf4llm`.
2. Sends the markdown content to the LLM for classification.
3. Keeps the markdown as the archive content.

If the PDF appears scanned, the node:

1. Sends the PDF pages as model input.
2. Asks the LLM to extract the full content as markdown.
3. Sets `scanned: true`.

This split is important because text PDFs are faster and more deterministic, while scanned PDFs need vision-capable extraction.

## Metadata Rules

The agent chooses a title that helps a human recognize the document in search results. Good titles combine document type, correspondent, and period or subject:

- `Rechnung Randstad Consulting 05/2026`
- `Gutschrift Example GmbH 2026-04`
- `Versicherung Police Update 2026`
- `Finanzamt Bescheid Umsatzsteuer 2025`

The `correspondent` must be the external party, not the owner of the Spark installation. The extraction prompt asks the model to reuse existing correspondents when possible. The node supplies the current correspondent names from Paperless to reduce duplicate entities such as `Google`, `Google Ireland`, and `Google Ireland Ltd`.

## Tag Rules

The first tag always represents document direction:

- `EINGANG`: a document received from the correspondent.
- `AUSGANG`: a document sent to the correspondent.

Additional tags describe document type:

- `RECHNUNG`: invoice.
- `GUTSCHRIFT`: credit note.
- `BANK`: bank document or statement.
- `STEUER`: tax-related document.
- `VERSICHERUNG`: insurance document.
- `VERTRAG`: contract or contract change.
- `BEHOERDE`: official authority correspondence.
- `SONSTIGE`: fallback only when no specific tag fits.

The node maps German prompt labels to the `Tag` enum in `src.paperless.client`.

## Upload Contract

The upload node resolves the extracted correspondent before uploading:

1. Trim the correspondent name.
2. Compare case-insensitively with existing Paperless correspondents.
3. Reuse the existing id when found.
4. Create a new correspondent with matching disabled when no match exists.

Then it calls `PaperlessClient.upload_document()` with:

- `local_path`: original PDF.
- `title`: extracted title or the file stem.
- `tags`: extracted tag list.
- `correspondent`: resolved correspondent id.
- `created`: extracted document date.
- `content`: extracted markdown content.
- `custom_fields`: document number when `serial_number` is not empty.

The current Paperless category is `Category.EASY_PLATFORM`.

## Paperless API Behavior

The client first uploads the original PDF to `/api/documents/post_document/`. When content or custom fields are present, it waits for the consume task to finish, retrieves the related document id, and patches `/api/documents/{document_id}/` with extracted content and custom fields.

The custom field used for the serial number is `CustomField.NUMBER`.

## Failure Modes

The agent should report these cases clearly:

- Non-PDF upload: HTTP 400, only PDFs accepted.
- Empty or unreadable file: fail before upload.
- Paperless authentication failure: include HTTP status context.
- Paperless duplicate: return duplicate id when possible.
- Consume task timeout: fail with task id and timeout seconds.
- Consume task failure: include Paperless task result.
- LLM extraction failure: keep the original PDF unmodified and return task errors.
- Invalid extracted date or missing required fields: fail before upload.

## Implementation Notes For The Subagent

Recommended files to use or extend:

- `src/api/paperless.py` for endpoint behavior and duplicate handling.
- `src/agent/workflows/paperless.py` for graph wiring.
- `src/agent/nodes/paperless/extract.py` for text/scanned extraction.
- `src/agent/nodes/paperless/upload.py` for upload and correspondent resolution.
- `src/paperless/client.py` for REST calls to Paperless.
- `src/schema/paperless/paperless.py` for extraction and upload result models.

Keep extraction and upload as separate nodes. That makes failures easier to diagnose: a document can fail because the model could not extract reliable metadata, or because Paperless rejected the upload. Those are different operational problems.

## Acceptance Criteria

- A text PDF is converted to markdown and uploaded with title, date, correspondent, tags, and content.
- A scanned PDF uses the scanned extraction path and sets `scanned: true`.
- A document with an invoice number stores that number in the Paperless number custom field.
- Existing correspondents are reused case-insensitively.
- Duplicate documents return a duplicate response instead of a generic failure.
- Unknown or unsupported file types are rejected before the agent calls the LLM or Paperless.
