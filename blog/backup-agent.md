---
title: "Backup Agent"
description: "A daily backup subagent that runs Borg archive workflows and records structured backup results."
---

# Backup Agent

The backup agent protects Spark's operational data. It runs a daily Borg archive workflow, captures the result of each backup step, and writes structured logs so operators can see whether the accounting archive, database state, and generated documents are recoverable.

This agent should be conservative. It should not clean old archives unless retention is explicitly configured, and it should never hide a failed backup behind a successful final message.

## Mermaid Overview

Hermes Agent or a scheduler calls the backup API. The backup agent runs the Borg workflow, writes structured logs, and returns the backup status to Hermes.

```mermaid
flowchart TB
    subgraph Harness["Hermes Agent Harness"]
        H["Hermes Agent<br/>or scheduler"]
    end

    subgraph API["Spark API Zoo"]
        A["backup endpoint"]
    end

    subgraph Agent["Backup Agent"]
        S1["Run preflight checks"]
        S2["Create database dumps"]
        S3["Run Borg archive"]
        S4["Run optional prune/check"]
        S5["Write structured logs"]
    end

    subgraph Systems["External Systems"]
        D["PostgreSQL databases"]
        B["Borg repository"]
        L["agent.log.jsonl"]
    end

    H --> A
    A --> S1
    S1 --> S2
    S2 --> D
    D --> S3
    S3 --> B
    B --> S4
    S4 --> S5
    S5 --> L
    S5 --> A
    A -- "backup status" --> H
```

## Primary Responsibility

The backup agent should run scheduled Borg backups and log the outcome.

The minimum responsibility is:

```text
preflight checks -> Borg create -> optional Borg prune/check -> structured log -> status report
```

The agent should cover the data that matters for the Spark accounting workflow:

- PostgreSQL database dumps or mounted database backup files.
- Paperless media and export directories, when available locally.
- Generated invoice PDFs and ZIP outputs.
- Configuration needed for recovery, excluding secrets when policy requires that.
- Application logs that help explain recent failures.

The exact backup sources should be configuration-driven because deployments differ.

## Inputs

Recommended configuration:

- `BACKUP_ENABLED`: `true` or `false`.
- `BACKUP_SCHEDULE`: cron-like schedule or external scheduler name.
- `BORG_REPO`: Borg repository path or remote repository.
- `BORG_PASSPHRASE` or a configured Borg key mechanism.
- `BACKUP_SOURCES`: newline- or comma-separated paths to archive.
- `BACKUP_EXCLUDES`: optional exclude patterns.
- `BACKUP_ARCHIVE_PREFIX`: default `spark`.
- `BACKUP_RETENTION_DAILY`: number of daily archives to keep.
- `BACKUP_RETENTION_WEEKLY`: number of weekly archives to keep.
- `BACKUP_RETENTION_MONTHLY`: number of monthly archives to keep.
- `BACKUP_RUN_CHECK`: whether to run `borg check`.
- `BACKUP_LOG_FILE`: file for structured backup logs, for example `agent.log.jsonl`.

Recommended runtime input:

```json
{
  "mode": "scheduled",
  "dry_run": false,
  "run_check": true,
  "run_prune": true
}
```

## Outputs

The backup agent should return a structured status object:

```json
{
  "ok": true,
  "archive": "spark-2026-06-30T01:00:00",
  "repository": "/backup/borg/spark",
  "started_at": "2026-06-30T01:00:00Z",
  "finished_at": "2026-06-30T01:02:41Z",
  "duration_seconds": 161,
  "steps": [
    {
      "name": "preflight",
      "ok": true
    },
    {
      "name": "borg_create",
      "ok": true,
      "returncode": 0
    }
  ]
}
```

For failures, `ok` must be `false`, and the response should include the failing step, return code, stderr summary, and next action.

## Preflight Checks

Before running Borg, the agent should verify:

- Borg executable is available.
- Repository is configured.
- Sources exist and are readable.
- Repository is reachable.
- Passphrase or key access is configured.
- There is enough free disk space for temporary dumps.
- Database dump command is available if database dumps are part of the backup.

If a source path is optional, mark it as skipped. If a required source path is missing, fail the run before creating an incomplete archive.

## Database Backup Strategy

The safest default is to archive database dumps rather than raw live database files.

Recommended sequence:

1. Create a timestamped temporary backup directory.
2. Run `pg_dump` for the FinTS database.
3. Run `pg_dump` for the Hermes invoice database.
4. Include the dump files in the Borg source list.
5. Delete temporary dumps only after Borg create succeeds or after logs capture the failure context.

The current database stores are split by environment prefix:

- `FINTS` for `fin_transactions`.
- `HERMES` for `outgoing_invoices`.

The backup agent should read the same PostgreSQL env keys used by `DatabaseStore` where possible.

## Borg Create

The archive name should be stable and sortable:

```text
{BACKUP_ARCHIVE_PREFIX}-{YYYY-MM-DDTHH:MM:SS}
```

Recommended Borg command shape:

```text
borg create --stats --json {repo}::{archive_name} {sources...}
```

The agent should capture:

- Command return code.
- Start and finish timestamps.
- Archive name.
- Borg JSON summary when available.
- A short stderr summary.

Do not log secrets, passphrases, tokens, or full environment dumps.

## Retention And Check

Retention should be explicit. If pruning is enabled, use configured keep counts and log the prune result separately.

Recommended Borg prune command shape:

```text
borg prune --list --keep-daily N --keep-weekly N --keep-monthly N {repo}
```

Repository checks can be expensive, so make them configurable:

```text
borg check {repo}
```

For daily workflows, a lightweight check or periodic weekly full check may be more practical than a full check after every archive.

## Logging Contract

Use structured logs compatible with the existing Spark logging style. The project already has:

- `Logger`
- `ConsoleLogSink`
- `TextFileLogSink`
- `LogEvent`

Each backup step should emit an event with:

- `level`: `INFO`, `WARNING`, or `ERROR`.
- `event_type`: for example `backup.preflight`, `backup.create`, `backup.prune`, `backup.check`.
- `component`: `backup_agent`.
- `run_id`: unique id for the backup run.
- `payload`: step-specific structured data.
- `error`: short error text when a step fails.

Good logging makes it possible to answer these questions quickly:

- Did the backup run today?
- Which archive was created?
- Which sources were included?
- Did Borg return success?
- Was retention applied?
- Is recovery verification passing?

## Recovery Verification

A backup workflow is incomplete unless restore is periodically tested. The daily agent does not need to restore every archive, but it should support a verification mode.

Recommended verification checks:

- List the latest archive.
- Confirm expected source paths are present in the archive manifest.
- Confirm database dump files are non-empty.
- Optionally extract the latest dump to a temporary location and validate that it can be read.

Verification mode should be read-only against production data.

## Failure Modes

The backup agent should explicitly report:

- Borg executable missing.
- Repository not reachable.
- Authentication or passphrase failure.
- Required source path missing.
- Database dump failed.
- Borg create failed.
- Borg prune failed after successful create.
- Borg check failed.
- Log file not writable.

If create succeeds but prune or check fails, the overall status should be `warning` or `ok_with_warnings` rather than pretending the whole workflow failed. The archive exists, but maintenance needs attention.

## Implementation Notes For The Subagent

Recommended files to use or extend:

- `src/log/log.py` for structured event emission.
- `src/log/sink.py` for JSONL-style rotating file output.
- `src/database/base.py` for database environment conventions.
- A new module such as `src/agent/agent/backup.py` for orchestration.
- A new workflow such as `src/agent/workflows/backup.py` if this should follow the graph pattern.
- A new API endpoint such as `POST /backup/run` if manual triggering is needed.

Keep shell execution isolated in one service class. Build command arrays, avoid string concatenation, and redact secrets before logging.

## Acceptance Criteria

- The daily run creates a Borg archive with the configured sources.
- The agent logs one structured event per major step.
- Missing required sources fail during preflight.
- Database dumps are included when database backup is enabled.
- Borg return codes are captured and surfaced.
- Retention and check steps are optional and logged separately.
- The final status clearly distinguishes success, failure, and success with warnings.
