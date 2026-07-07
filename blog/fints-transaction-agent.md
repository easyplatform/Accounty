---
title: "FinTS Transaction Agent"
description: "A practical subagent for fetching recent bank transactions through FinTS and storing them in Spark's transaction database."
---

# FinTS Transaction Agent

The FinTS transaction agent is the bank-ingestion worker for Spark. Its job is narrow and important: connect to configured FinTS bank accounts, fetch the recent transaction history, normalize every transaction into the Spark schema, and persist only new or updated rows in PostgreSQL. The agent gives the rest of the accounting workflow a reliable transaction ledger that can later be matched against invoices, credit notes, and archived Paperless documents.

This agent should be boring in the best possible way. It should not interpret transactions, guess invoice status, or modify Paperless documents. It owns bank retrieval, transaction normalization, deduplication, and database storage.

## Mermaid Overview

The Spark API acts as the subagent zoo gate. Hermes Agent calls the API, the API runs the FinTS transaction agent, and Hermes receives a synchronization report back.

```mermaid
flowchart TB
    subgraph Harness["Hermes Agent Harness"]
        H["Hermes Agent<br/>requests transaction sync"]
    end

    subgraph API["Spark API Zoo"]
        A["POST /fints/update"]
    end

    subgraph Agent["FinTS Transaction Agent"]
        S1["Load configured IBANs"]
        S2["Fetch recent bank transactions"]
        S3["Normalize and deduplicate"]
        S4["Build sync report"]
    end

    subgraph Systems["External Systems"]
        B["Bank via FinTS"]
        D["fin_transactions DB"]
    end

    H --> A
    A --> S1
    S1 --> S2
    S2 --> B
    B --> S2
    S2 --> S3
    S3 --> D
    D --> S4
    S4 --> A
    A -- "transactions + counters" --> H
```

## Primary Responsibility

The agent fetches booked transactions from one or more configured IBANs and stores them in the `fin_transactions` table. It currently maps to the FastAPI endpoint `POST /fints/update`, implemented through `FintsApiHelper.update_transactions()`.

For each configured IBAN, the agent:

1. Builds a `FinTS_Wrapper` for the account.
2. Fetches the last 10 days of transactions.
3. Normalizes FinTS or CAMT transaction data into Spark's `Transaction` model.
4. Adds account context, especially `account_iban` and `account_blz`.
5. Saves rows through `FinTransactionStore.save_transactions()`.
6. Returns per-account and total counters for fetched, inserted, existing, and updated rows.

The agent is intentionally idempotent. Running it every hour or every day should not create duplicate rows because each transaction is identified by a stable `transaction_hash`.

## Inputs

The runtime input is configuration rather than a natural-language prompt.

Required FinTS configuration:

- `FIN_IBAN_CHECK`: comma-separated list of IBANs to synchronize.
- `FIN_BLZ`: German bank code.
- `FIN_LOGIN`: FinTS login user.
- `FIN_PWD`: FinTS PIN or password.
- `FIN_ENDPOINT`: FinTS bank endpoint.
- `FIN_PRODUCT_ID`: registered FinTS product id.

Required database configuration:

- `POSTGRES_HOST`
- `POSTGRES_PORT`
- `POSTGRES_FINTS_USER`
- `POSTGRES_FINTS_PWD`
- `POSTGRES_FINTS_DB`

The API request body is empty for the main update endpoint. Account selection comes from `FIN_IBAN_CHECK`.

## Outputs

The update endpoint returns a JSON object shaped for operations and debugging:

```json
{
  "ok": true,
  "ibans": ["DE..."],
  "accounts": [
    {
      "iban": "DE...",
      "fetched": 12,
      "inserted": 2,
      "existing": 10,
      "updated": 0
    }
  ],
  "fetched": 12,
  "inserted": 2,
  "existing": 10,
  "updated": 0,
  "transactions": []
}
```

The `transactions` array contains all rows currently known to the transaction store, ordered by database id. Each row includes:

- `id`
- `account_iban`
- `account_blz`
- `amount`
- `currency`
- `date`
- `purpose`
- `applicant_name`
- `applicant_bin`
- `applicant_iban`
- `end_to_end_reference`
- `additional_purpose`
- `paperless_doc_id`
- `created_at`
- `updated_at`

## Database Contract

The agent stores rows in `fin_transactions`. The important columns are:

- `transaction_hash`: unique SHA-256 hash used for idempotency.
- `amount`: normalized numeric amount.
- `currency`: currency code, normally `EUR`.
- `date`: booking date.
- `purpose`: payment purpose or remittance text.
- `applicant_name`: counterparty name.
- `applicant_iban`: counterparty IBAN when provided.
- `end_to_end_reference`: SEPA reference when available.
- `additional_purpose`: additional remittance text.
- `paperless_doc_id`: optional link to an archived Paperless document.
- `raw_data`: full JSONB copy of the normalized transaction payload.

The transaction hash deliberately ignores `paperless_doc_id`. That allows a transaction to be linked to a Paperless document later without changing the deduplication identity.

## Workflow Details

### Account Selection

`FintsApiHelper._get_update_ibans()` reads `FIN_IBAN_CHECK`, splits it by comma, strips whitespace, removes duplicates while preserving order, and rejects empty configuration with HTTP 400.

### FinTS Fetch

`FinTS_Wrapper.get_10_day_transactions()` selects a date range from today back 10 days. The lower-level `get_transactions()` method opens a FinTS client session, handles initial TAN setup, selects the SEPA account by IBAN, requests transactions, and normalizes the response.

The wrapper supports both regular FinTS transaction objects and XML/CAMT streams. XML streams are converted with `camt053_to_dict()` and then wrapped as FinTS transaction objects before serialization.

### TAN Handling

If the bank requires a TAN, the wrapper prints the challenge and either waits for app confirmation or asks for a TAN in the terminal. This means the current implementation is suitable for supervised execution unless the bank supports a decoupled flow that can be confirmed externally.

For unattended scheduled sync, the code should either use a bank flow that does not require interactive TAN for transaction retrieval or add a scheduler guard that marks the run as `waiting_for_tan` instead of hanging silently.

### Normalization

Every transaction is validated through `src.schema.fin.fin.Transaction`. The store then extracts the fields needed for matching and reporting, converts amounts to floats, stores dates as date columns, and keeps the original payload in `raw_data`.

Amount normalization accepts numeric values and strings with comma or dot decimal separators. Before hashing, amounts are rounded to two decimals to avoid duplicate rows caused by representation differences.

### Idempotent Save

The store inserts with PostgreSQL `ON CONFLICT DO NOTHING` on `transaction_hash`. If a row already exists, the store loads it and may update `paperless_doc_id` when the caller supplied one and the existing row does not yet have a document link.

The result counters have this meaning:

- `inserted`: new database rows.
- `existing`: transactions already known by hash.
- `updated`: existing rows that gained a missing `paperless_doc_id`.

## Link To Paperless

The agent also supports the small linking endpoint `POST /fints/paperless`. It accepts:

- `database_id`: id from `fin_transactions`.
- `paperless_id`: document id from Paperless.

It updates `fin_transactions.paperless_doc_id` and returns:

```json
{
  "ok": true,
  "database_id": 123,
  "paperless_id": 456
}
```

This endpoint should normally be called by the transaction matching agent after a confident document match.

## Failure Modes

The agent should make these failures visible:

- Missing `FIN_IBAN_CHECK`: return HTTP 400 with a configuration message.
- Unknown IBAN: raise a FinTS error saying no account was found for that IBAN.
- Invalid credentials or endpoint: report FinTS client initialization failure.
- TAN required in a non-interactive environment: log the challenge state and fail or pause explicitly.
- Database unavailable: let the database exception surface with enough context for operations.
- Invalid transaction payload: fail before insert so corrupted data does not enter the ledger.

## Implementation Notes For The Subagent

Keep the agent deterministic and small. The core code path should be:

```text
configuration -> FinTS fetch -> schema validation -> stable hash -> database upsert -> counters
```

Recommended files to use or extend:

- `src/api/fints.py` for endpoint orchestration.
- `src/fin/fin.py` for FinTS protocol handling.
- `src/database/fin.py` for persistence and deduplication.
- `src/schema/fin/fin.py` for transaction validation models.

Do not put matching logic into this agent. Matching belongs to the transaction matching agent because it needs invoice rows, Paperless search, amount tolerance rules, and confidence scoring.

## Acceptance Criteria

- Running `POST /fints/update` with two configured IBANs fetches both accounts and reports per-account counters.
- Re-running the same update does not create duplicate transaction rows.
- A transaction from account A and a transaction from account B both retain their own `account_iban`.
- `paperless_doc_id` can be attached later without changing the transaction hash.
- The agent returns all stored transactions in a consistent shape.
- Missing or empty `FIN_IBAN_CHECK` fails with a clear HTTP 400 response.
