---
title: "Transaction Matching Agent"
description: "A reconciliation subagent that links bank transactions to outgoing invoices, credit notes, or archived Paperless documents."
---

# Transaction Matching Agent

The transaction matching agent reconciles money movement with accounting evidence. It reads bank transactions from the FinTS transaction database, compares them with outgoing invoice rows, credit-note rows, and Paperless archive documents, then writes back the strongest links when confidence is high.

This agent is the accounting connective tissue in Spark. The FinTS agent knows what happened in the bank. The invoice agent knows what was billed. The Paperless upload and search agents know which documents exist. The matching agent brings those facts together.

## Mermaid Overview

Hermes Agent calls the matching API when reconciliation is needed. The matching agent reads the transaction and invoice stores, asks Paperless for archive evidence, then either writes confident links or returns manual-review candidates.

```mermaid
flowchart TB
    subgraph Harness["Hermes Agent Harness"]
        H["Hermes Agent<br/>requests reconciliation"]
    end

    subgraph API["Spark API Zoo"]
        A["matching endpoint"]
    end

    subgraph Agent["Transaction Matching Agent"]
        S1["Load unmatched transactions"]
        S2["Collect invoice and document candidates"]
        S3["Score candidate matches"]
        S4{"Confident match?"}
        S5["Write database links"]
        S6["Create manual-review report"]
    end

    subgraph Systems["External Systems"]
        F["fin_transactions DB"]
        I["outgoing_invoices DB"]
        P["Paperless Search API"]
    end

    H --> A
    A --> S1
    S1 --> F
    F --> S2
    S2 --> I
    S2 --> P
    I --> S3
    P --> S3
    S3 --> S4
    S4 -- "yes" --> S5
    S5 --> F
    S5 --> I
    S4 -- "no or ambiguous" --> S6
    S5 --> A
    S6 --> A
    A -- "linked items + review cases" --> H
```

## Primary Responsibility

The matching agent should link each relevant `fin_transactions` row to one of:

- An outgoing invoice in `outgoing_invoices`.
- A credit note in `outgoing_invoices` using a credit-note id prefix such as `CN`.
- A Paperless document id when no invoice or credit-note ledger row exists.

The direct existing write points are:

- `FinTransactionStore.update_paperless_doc_id(database_id, paperless_id)`
- `OutgoingInvoiceStore.update_invoice_id_with_paperless_id(invoice_id, paperless_id)`
- `POST /fints/paperless`
- `POST /invoice/assign-paperless-document`

The agent should not fetch new bank data and should not upload documents. It should call the FinTS transaction agent and Paperless upload agent only as separate upstream steps when requested by an orchestration layer.

## Proposed Workflow

```text
load unmatched transactions
-> build candidate evidence from invoice ledger and Paperless search
-> score candidates
-> apply high-confidence links
-> return matches, skipped items, and manual-review cases
```

A practical run should use four phases:

1. **Candidate selection:** find transactions that do not yet have `paperless_doc_id`.
2. **Evidence retrieval:** search invoice rows and Paperless documents using transaction text, amount, date, and counterparty.
3. **Scoring:** assign confidence based on exact ids, amount equality, date proximity, counterparty similarity, and tags.
4. **Write-back:** update only matches above the configured auto-link threshold.

## Inputs

Recommended agent input:

```json
{
  "mode": "auto",
  "from_date": "2026-06-01",
  "to_date": "2026-06-30",
  "account_iban": "DE...",
  "min_confidence": 0.92,
  "dry_run": true
}
```

Useful optional fields:

- `transaction_ids`: explicit database ids to process.
- `include_already_linked`: default `false`.
- `max_date_delta_days`: default `14`.
- `amount_tolerance`: default `0.01`.
- `paperless_search_limit`: default `10`.

The first implementation can start with a dry-run report and add write-back after the scoring behavior is stable.

## Data Sources

### Bank Transactions

Use `FinTransactionStore.list_transactions()` or a more targeted query method if added later.

Relevant fields:

- `id`
- `account_iban`
- `amount`
- `currency`
- `date`
- `purpose`
- `applicant_name`
- `applicant_iban`
- `end_to_end_reference`
- `additional_purpose`
- `paperless_doc_id`

### Outgoing Invoices And Credit Notes

Use `OutgoingInvoiceStore.list_invoices()` and `OutgoingInvoiceStore.get(invoice_id)`.

Relevant fields:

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

Treat `INV...` rows as invoices and `CN...` rows as credit notes by prefix convention. If the project later changes prefixes, make them configurable.

### Paperless Documents

Use the document search agent:

- Search by exact invoice id or credit-note id.
- Search by counterparty plus month.
- Fetch document content for strong candidates.

Relevant result fields:

- `id`
- `title`
- `created`
- `correspondent`
- `tags`
- `number`
- `content`

## Candidate Extraction

The agent should extract likely identifiers from transaction text. Combine:

- `purpose`
- `additional_purpose`
- `end_to_end_reference`
- `applicant_name`

Look for:

- Invoice ids, for example `INV000123` or existing invoice-number formats.
- Credit-note ids, for example `CN000012`.
- German invoice markers such as `RE`, `Rechnung`, or `Gutschrift` when they appear near a number.
- Paperless document numbers from known archive conventions.

Exact ids are the strongest signal and should be searched first.

## Scoring Model

Use transparent scoring so manual review is easy. A suggested starting model:

- `+0.45`: exact invoice or credit-note id found in transaction text and candidate record.
- `+0.25`: amount matches expected gross amount within tolerance.
- `+0.20`: counterparty matches recipient or correspondent.
- `+0.10`: transaction date is within configured date window after document date.
- `+0.10`: Paperless tags match expected type and direction.
- `-0.30`: amount sign contradicts expected direction.
- `-0.20`: multiple candidates share the same exact id.
- `-0.15`: date is outside configured window.

Clamp the final score to `0.0` through `1.0`.

Recommended confidence bands:

- `>= 0.92`: auto-link.
- `0.70 - 0.91`: manual review.
- `< 0.70`: no match.

Do not auto-link when two candidates have similar high scores. Ambiguity should go to manual review.

## Amount Direction Rules

The amount sign depends on bank export conventions, so the agent should make direction configurable. A useful default:

- Customer payment for an outgoing invoice should be an incoming transaction.
- Refund or payout connected to a credit note may be an outgoing transaction.
- Bank fees and unrelated payments should not match invoices unless an exact document reference exists and amount signs make sense.

The agent should compare absolute amounts for equality, but still check sign as a separate direction signal.

## Write-Back Rules

When the best candidate is an outgoing invoice with a Paperless document:

1. Update the bank transaction with `paperless_doc_id`.
2. Update all invoice rows for that `invoice_id` with the same Paperless id.
3. Optionally mark invoice rows as `paid` only if product rules approve that behavior. The current code has a `paid` field but no dedicated paid-status endpoint, so this should remain a later explicit feature.

When the best candidate is only a Paperless document:

1. Update the bank transaction with `paperless_doc_id`.
2. Do not create invoice rows automatically.

When the candidate invoice row has no `paperless_id`:

1. Search Paperless by invoice id.
2. If one document is found with matching tags and amount/content, link both sides.
3. If no document is found, return a manual-review item or a suggested upload action.

## Output Contract

Recommended response:

```json
{
  "ok": true,
  "dry_run": true,
  "processed": 20,
  "auto_matches": [
    {
      "transaction_id": 10,
      "paperless_id": 123,
      "invoice_id": "INV000123",
      "confidence": 0.97,
      "reasons": ["exact invoice id", "amount match", "counterparty match"]
    }
  ],
  "manual_review": [
    {
      "transaction_id": 11,
      "confidence": 0.81,
      "candidates": []
    }
  ],
  "unmatched": []
}
```

Every match should include reason strings. They are essential for user trust and for debugging reconciliation mistakes.

## Failure Modes

The agent should handle:

- Missing database connectivity.
- No transactions in date range.
- Transaction already linked and `include_already_linked` is false.
- Paperless search unavailable.
- Multiple candidates above threshold.
- Exact id found but amount mismatch.
- Paperless document exists but has unexpected tags.
- Invoice row exists but has no amount suitable for matching.

## Implementation Notes For The Subagent

Recommended files to use or extend:

- `src/database/fin.py` for transactions and Paperless document linking.
- `src/database/invoice.py` for invoice and credit-note ledger rows.
- `src/api/paperless.py` or `src/paperless/client.py` for document search.
- `src/api/fints.py` for the existing transaction-to-Paperless update endpoint.
- `src/api/invoice.py` for invoice-to-Paperless update endpoint.

Start with a pure service class that has no LLM dependency. Matching should mostly be deterministic string, amount, and date logic. Add an LLM only for ambiguous document-content interpretation, and only after deterministic candidates have been selected.

## Acceptance Criteria

- The agent can produce a dry-run reconciliation report without changing the database.
- Exact invoice ids in transaction purposes are detected and scored highly.
- Amount mismatches prevent auto-linking even when text looks similar.
- Ambiguous high-scoring candidates are sent to manual review.
- Auto-link updates `fin_transactions.paperless_doc_id`.
- When an invoice id is linked to a Paperless document, all outgoing invoice rows for that id receive the same `paperless_id`.
