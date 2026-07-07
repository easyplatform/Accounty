# Accounty API — Controlled Subagents for Agent Harnesses

Accounty is an example API layer for agent harnesses such as [Hermes Agent](https://hermes-agent.nousresearch.com/).

Public GitHub repository: [easyplatform/Accounty](https://github.com/easyplatform/Accounty)

The idea is simple: do not give one general-purpose agent a random zoo of tools and expect it to reliably improvise a company process every time. Instead, implement the core business processes as clear, testable subagents behind explicit API endpoints. The agent harness can then orchestrate those endpoints, load the right operational skills, ask for human approval, and handle the work around the process.

This repository shows that pattern for accounting-style workflows:

- invoice creation
- document archiving
- document search and retrieval
- bank transaction synchronization
- transaction-to-document matching
- human-in-the-loop approval
- operational backup/archive workflows

## What This Repository Is

This is not a single autonomous accounting bot.

It is an API and workflow reference for building controlled agent systems. The API exposes focused actions that an agent harness can call safely. Each action has a narrow responsibility, predictable inputs, and structured outputs.

The agent harness — for example Hermes — should manage orchestration around the API:

- decide which workflow to call
- load the relevant skill or operating procedure
- ask the user for approval when needed
- coordinate follow-up steps
- schedule recurring jobs
- keep logs and traceability
- avoid broad direct access to databases or servers

## Why Not Just an MCP Tool Zoo?

MCP servers are useful, but a business process should not live only in an agent prompt.

For real workflows, the important steps should be implemented clearly:

1. fetch or receive the input
2. validate it
3. run a defined workflow
4. return structured output
5. stop for review when needed
6. write changes only through explicit, safe operations

Accounty follows that approach. The core process is implemented in normal software, while the agent harness manages the surrounding decisions and human interaction.

## Architecture Pattern

```text
User / Chat / Scheduler
        |
        v
Agent harness, e.g. Hermes Agent
        |
        | loads skills, asks approvals, coordinates follow-up steps
        v
Accounty / Spark API
        |
        | calls focused subagents and workflow nodes
        v
Business systems
(Paperless, invoice register, transaction database, backup storage, etc.)
```

The important boundary is the API. The agent should call safe endpoints rather than receiving broad database, server, or root access.

## Main API Entrypoint

- Server entrypoint: [`main.py`](main.py)

Current example endpoints include:

| Endpoint | Purpose |
|---|---|
| `POST /fints/update` | Fetch and store recent bank transactions. |
| `POST /fints/paperless` | Link a bank transaction row to a Paperless document id. |
| `POST /paperless/upload_document` | Upload a PDF and extract archive metadata. |
| `GET /paperless/search_document` | Search archived Paperless documents. |
| `GET /paperless/get_document/{document_id}` | Read one archived document with extracted content. |
| `POST /invoice/create` | Create invoice PDFs from a timesheet PDF and invoice numbers. |
| `GET /invoice/next-numbers` | Return the next invoice numbers. |
| `POST /invoice/create-row` | Create one outgoing invoice ledger row. |
| `POST /invoice/assign-paperless-document` | Link invoice rows to a Paperless document id. |

## Subagents

The blog post in this repository describes the subagent concept in more detail:

- [`blog/accounty.md`](blog/accounty.md)
- [`blog/accounty.pdf`](blog/accounty.pdf)

The main subagents are:

- **FinTS Transaction Agent** — imports and normalizes bank transactions.
- **Paperless Upload Agent** — turns PDFs into searchable archive records.
- **Document Search Agent** — retrieves archive evidence without mutating it.
- **Invoice Creation Agent** — generates invoice drafts from signed timesheets.
- **Transaction Matching Agent** — links payments to invoices and documents with confidence checks.
- **Backup/Archive Workflow** — keeps operational data recoverable.

## Skills for Agent Harnesses

The `skill/` folder contains public, sanitized Hermes-style skills for the Accounty workflows.

Skills describe how the harness should use the API safely. They are the operational knowledge layer around the subagents: when to call an endpoint, what to verify, when to stop for approval, and what follow-up actions are allowed.

Included examples:

- [`skill/paperless/SKILL.md`](skill/paperless/SKILL.md)
- [`skill/invoice_stream/SKILL.md`](skill/invoice_stream/SKILL.md)
- [`skill/spark_invoice_create/SKILL.md`](skill/spark_invoice_create/SKILL.md)
- [`skill/timesheet/SKILL.md`](skill/timesheet/SKILL.md)
- [`skill/invoice_management/SKILL.md`](skill/invoice_management/SKILL.md)
- [`skill/fints_paperless_matcher/SKILL.md`](skill/fints_paperless_matcher/SKILL.md)
- [`skill/hook_receiver/SKILL.md`](skill/hook_receiver/SKILL.md)
- [`skill/stirling_pdf/SKILL.md`](skill/stirling_pdf/SKILL.md)

These skills intentionally avoid private hostnames, tokens, passwords, spreadsheet ids, email addresses, and personal signatures.

## Security Model

A key design goal is least privilege.

The agent harness should not run as root, administrator, or database owner. It should use dedicated technical users and tokens with only the permissions needed for the workflow.

Examples:

- A database user should access only the tables, columns, or procedures needed by the workflow.
- A server user should not have broad sudo access.
- Write operations should go through narrow API endpoints such as `POST /invoice/assign-paperless-document` or `POST /fints/paperless`.
- Sensitive prompts, invoices, contracts, and transaction data can be handled with local or self-hosted LLMs where appropriate.

This keeps the agent harness useful without giving it unrestricted access to the underlying systems.

## Further Reading

- Main blog post: [`blog/accounty.md`](blog/accounty.md)
- PDF export: [`blog/accounty.pdf`](blog/accounty.pdf)
- LinkedIn draft: [`blog/linkedin.md`](blog/linkedin.md)

## Status

This repository is a reference implementation and experiment. It demonstrates how to structure agent-accessible company workflows as explicit APIs and skills instead of relying on an agent to improvise the full process from a tool list.
