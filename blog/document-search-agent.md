---
title: "Document Search Agent"
description: "A Paperless-backed search subagent for finding archived documents by text, tags, metadata, and document id."
---

# Document Search Agent

The document search agent is the retrieval worker for the Paperless archive. It searches archived documents by full-text query and tags, returns concise result summaries, and can fetch a single document with its extracted content and document number.

This agent is what other subagents should use when they need evidence from the document archive. It should not upload files, alter metadata, or decide accounting matches by itself. Its value is reliable retrieval with a stable response shape.

## Mermaid Overview

Hermes Agent asks the Spark API for documents. The API calls the document search agent, which queries Paperless and returns compact search results or one full document.

```mermaid
flowchart TB
    subgraph Harness["Hermes Agent Harness"]
        H["Hermes Agent<br/>asks for archive evidence"]
    end

    subgraph API["Spark API Zoo"]
        A1["GET /paperless/search_document"]
        A2["GET /paperless/get_document/{id}"]
    end

    subgraph Agent["Document Search Agent"]
        S1["Resolve query and tags"]
        S2["Search Paperless archive"]
        S3["Normalize result summaries"]
        S4["Fetch full document when requested"]
    end

    subgraph Systems["External Systems"]
        P["Paperless API"]
    end

    H --> A1
    H --> A2
    A1 --> S1
    S1 --> S2
    S2 --> P
    P --> S3
    S3 --> A1
    A2 --> S4
    S4 --> P
    P --> S4
    S4 --> A2
    A1 -- "search summaries" --> H
    A2 -- "document content" --> H
```

## Primary Responsibility

The search agent maps to two existing endpoints:

- `GET /paperless/search_document`
- `GET /paperless/get_document/{document_id}`

The first endpoint returns search summaries. The second returns one document with full content and number custom field.

The workflow is:

```text
query/tags -> Paperless API search -> correspondent lookup -> normalized summaries
document id -> Paperless API get -> summary + number + content
```

## Search Inputs

`GET /paperless/search_document` accepts:

- `query`: optional full-text search string.
- `tag`: optional list of tag names.
- `limit`: maximum result count, default `25`.

Example calls:

```text
/paperless/search_document?query=INV000123
/paperless/search_document?tag=Rechnung&tag=Ausgang
/paperless/search_document?query=Randstad%20Mai%202026&tag=Rechnung&limit=10
```

Tag names are resolved against the `Tag` enum. The resolver is case-insensitive after normalization to uppercase and accepts German umlaut variants by converting `OE`, `AE`, and `UE` style names to enum members where possible.

Valid tag concepts are:

- `EINGANG`
- `AUSGANG`
- `STEUER`
- `GUTSCHRIFT`
- `BANK`
- `SONSTIGE`
- `VERSICHERUNG`
- `RECHNUNG`
- `VERTRAG`
- `BEHOERDE`

## Search Outputs

The search response is:

```json
{
  "ok": true,
  "count": 2,
  "results": [
    {
      "id": 123,
      "title": "Rechnung Example 05/2026",
      "created": "2026-05-31",
      "correspondent": "Example",
      "tags": ["Ausgang", "Rechnung"]
    }
  ]
}
```

Each result is intentionally compact. It includes enough information for a human or another agent to decide whether to call `get_document` for the full content.

## Get Document Inputs

`GET /paperless/get_document/{document_id}` accepts:

- `document_id`: Paperless document id.

The endpoint raises HTTP 404 if Paperless reports that the document does not exist.

## Get Document Outputs

The document response is:

```json
{
  "ok": true,
  "document": {
    "id": 123,
    "title": "Rechnung Example 05/2026",
    "created": "2026-05-31",
    "correspondent": "Example",
    "tags": ["Ausgang", "Rechnung"],
    "number": "INV000123",
    "content": "# Extracted markdown..."
  }
}
```

The `number` field comes from the Paperless custom field `CustomField.NUMBER`. It is the document serial number captured by the upload agent, such as an invoice number, credit-note number, or contract number.

## Retrieval Strategy

For a human search request, the agent should build a narrow Paperless query first:

1. Use explicit identifiers as the query, for example invoice id, credit-note id, order number, or IBAN fragment.
2. Add tags when the user gives a document type.
3. Use a small limit for precise identifiers and a larger limit for broad text.
4. Return summaries first.
5. Fetch full document content only for candidate documents that need inspection.

For another subagent, retrieval should be deterministic:

- Invoice matching should search invoice id first.
- Credit-note matching should search credit-note id first.
- Bank-document matching should search by amount, date, account, and counterparty text when available.
- Manual review UIs should show title, correspondent, date, and tags before content.

## Tag Filtering

Paperless search receives tags as numeric ids through `tags__id__in`. That means the search agent must resolve names before calling Paperless.

If a tag is unknown, the endpoint returns HTTP 400 with a list of valid tag names. This is better than silently ignoring a wrong tag because a misspelled tag could otherwise produce a broad and misleading result set.

## Correspondent Names

Paperless document search returns correspondent ids. The agent resolves those ids by calling `list_correspondents()` and building an id-to-name map. The normalized result therefore contains `correspondent` as a human-readable name.

If a document has a correspondent id that is no longer found in the list, the result should keep `correspondent` as `null` rather than inventing a name.

## How Other Agents Should Use It

The transaction matching agent should use this search agent as a read-only archive lookup.

Recommended matching sequence:

1. Search by exact invoice or credit-note id from the transaction purpose.
2. Search by extracted document number when a candidate id is visible.
3. Search by counterparty and month when no exact id exists.
4. Fetch full content for only the strongest candidates.
5. Let the matching agent score the result. The search agent only retrieves.

The backup agent can use search only for verification checks, for example confirming that recently uploaded documents are still discoverable before a backup run.

## Failure Modes

The agent should report:

- Unknown tag: HTTP 400 with valid options.
- Paperless authentication failure: HTTP status from Paperless.
- Paperless unavailable: connection failure.
- Document id not found: HTTP 404.
- Unexpected Paperless response shape: explicit parse or key error, not empty success.

## Implementation Notes For The Subagent

Recommended files to use or extend:

- `src/api/paperless.py` for search and get-document endpoint logic.
- `src/paperless/client.py` for `search_documents()` and `get_document()`.
- `src.paperless.client.Tag` for tag ids.
- `src.paperless.client.CustomField.NUMBER` for document number extraction.

Keep this agent read-only. If a search result needs a tag fix, document-number patch, or invoice link, route that action through the upload agent, invoice agent, or matching agent.

## Acceptance Criteria

- Search by query returns normalized summaries with id, title, date, correspondent, and tags.
- Search by one or more tags passes numeric tag ids to Paperless.
- Unknown tags are rejected with a clear error.
- Fetching a document returns its number custom field and full content.
- Fetching a missing document returns HTTP 404.
- The agent performs no archive mutations during search.
