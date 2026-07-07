---
name: fints-paperless-matcher
description: Match FinTS bank transactions to Paperless documents by name, date, amount, and invoice number. Use when Accounty needs to connect payments with archived invoices or credit notes.
version: 1.0.0
platforms: [linux]
metadata:
  hermes:
    tags: [fints, paperless, matching, invoices, reconciliation]
    category: accounty
required_environment_variables:
  - name: SPARK_API_BASE_URL
    prompt: Base URL of the Spark API
    required_for: Paperless document lookup and update calls
  - name: SPARK_API_TOKEN
    prompt: Bearer token for the Spark API
    required_for: authenticated API calls
  - name: POSTGRES_FINTS_DB
    prompt: FinTS transaction database name
    required_for: direct transaction queries when enabled
---

# FinTS → Paperless Matcher

Match bank transactions with archived Paperless documents so Accounty can show
which payment belongs to which invoice, credit note, or bank document. The
matcher should be conservative: high-confidence matches can be written back;
ambiguous cases should become a manual-review report.

## When to Use

- The user asks whether a payment belongs to an archived invoice or credit note.
- A reconciliation workflow needs to fill `paperless_doc_id` for bank
  transactions.
- A FinTS sync has imported new transactions and Paperless already contains the
  related documents.

Not for: fetching new bank transactions, uploading documents, or changing
invoice amounts.

## Matching Inputs

Use transaction fields such as:

- transaction id
- booking date
- amount and currency
- purpose / remittance text
- applicant or counterparty name
- end-to-end reference
- existing `paperless_doc_id`

Use Paperless document fields such as:

- document id
- title
- correspondent
- created date
- tags
- document number
- extracted content

## Matching Strategy

1. **Exact identifiers first** — search for invoice numbers, credit-note
   numbers, order numbers, or document numbers in the transaction text.
2. **Name mapping** — normalize counterparty names before comparing them with
   Paperless correspondents.
3. **Date proximity** — prefer documents close to the transaction date.
4. **Amount check** — compare absolute amounts within a small tolerance.
5. **Tag check** — invoice, credit-note, bank, incoming, and outgoing tags help
   confirm the direction.
6. **Manual review** — if two candidates score similarly, do not auto-link.

## Suggested Confidence Bands

| Confidence | Action |
|---|---|
| high | Link automatically only when policy allows it. |
| medium | Return a review item with reasons and candidates. |
| low | Leave unmatched and explain why. |

Every match result should include reason strings, for example `exact invoice
number`, `amount match`, `counterparty match`, or `date outside window`.

## Write-Back Rules

When a match is approved:

1. Update the bank transaction with the Paperless document id.
2. If the document belongs to an outgoing invoice, also link all invoice rows
   for that invoice id.
3. Do not mark an invoice as paid unless the product rules explicitly allow it.

## Pitfalls

- Do not match solely by name; many vendors and customers recur monthly.
- Do not auto-link when the amount sign contradicts the expected direction.
- Payment processor text may contain the real vendor in the purpose rather than
  the applicant name.
- Bank-internal transactions and fees may have no Paperless document.
- Never include database passwords or private hostnames in match reports.

## Verification

After linking, fetch the transaction again and confirm `paperless_doc_id` is set
as expected. Then fetch the Paperless document and confirm its title, amount,
date, and tags still support the match.
