---
name: hook-receiver
description: Process Spark hook bridge requests by reading unprocessed hook rows from a shared database and completing them with an answer. Use when an Accounty/Spark workflow needs approval, missing information, or a human-readable acknowledgement.
version: 1.1.0
platforms: [linux]
metadata:
  hermes:
    tags: [hooks, approval, postgres, human-in-the-loop]
    category: accounty
required_environment_variables:
  - name: POSTGRES_HOST
    prompt: Shared Postgres host
    required_for: database access
  - name: POSTGRES_PORT
    prompt: Shared Postgres port
    required_for: database access
  - name: POSTGRES_HOOK_USER
    prompt: Hook database user
    required_for: database access
  - name: POSTGRES_HOOK_PWD
    prompt: Hook database password
    required_for: database access
  - name: POSTGRES_HOOK_DB
    prompt: Hook database name
    required_for: database access
  - name: HOOK_SECRET
    prompt: Shared webhook signing secret
    required_for: webhook signature validation
---

# Spark Hook Receiver

When a Spark workflow needs outside input, it writes a hook request to a shared
`hook_messages` table and sends a signed webhook notification. The webhook is
only a wake-up signal. The receiver still reads the database, processes every
`unprocessed` row, and marks each handled row as `completed`.

## When to Use

- A workflow asks for explicit approval before a write, archive, or send step.
- A workflow needs missing information from a human.
- A workflow emits an informational message that should be acknowledged.

Not for: bypassing user approval, calling requester-side hook code, or storing
secrets in hook payloads.

## Webhook Contract

The webhook should include a GitHub-style event name and delivery id:

```text
X-GitHub-Event: hook.created
X-GitHub-Delivery: <uuid>
X-Hub-Signature-256: sha256=<hmac>
```

Validate the HMAC over the raw request body with `HOOK_SECRET` before waking the
agent. Do not log the secret or the full payload if it may contain sensitive
data.

## Table Contract

| Column | Meaning |
|---|---|
| `id` | Hook request id. |
| `kind` | `info`, `approval`, or `request_for_info`. |
| `status` | Spark inserts `unprocessed`; the receiver writes `completed`. |
| `message` | Human-readable request text. |
| `payload` | JSON object with request details. |
| `answer` | JSON object written by the receiver. |
| `created_at` | Insert timestamp. |

## Agent Procedure

1. Validate the webhook signature.
2. Connect to the hook database using environment variables.
3. Query `hook_messages` where `status = 'unprocessed'`, ordered by creation
   time.
4. For every row:
   - `info`: acknowledge receipt.
   - `approval`: decide or ask the user, then write `approved: true/false`.
   - `request_for_info`: provide the missing field or return an error answer.
5. Update the same row with `status = 'completed'` and a JSON `answer`.

## Recommended Answer Shapes

```json
{"received": true}
```

```json
{"approved": true}
```

```json
{"approved": false, "reason": "The requested action was not approved."}
```

```json
{"field_name": "provided value"}
```

## Pitfalls

- The webhook body may include a `hook_id`, but still query all unprocessed
  rows so missed notifications do not leave work stuck.
- Never complete an approval row as approved unless the policy or user actually
  approves it.
- Do not put passwords, API tokens, or private URLs in `answer` unless the
  requesting system explicitly requires a non-secret identifier.
- Make updates idempotent: if a row is already `completed`, leave it unchanged.

## Verification

After processing, confirm that no intended hook rows remain with
`status = 'unprocessed'` and that each completed row has a valid JSON `answer`.
