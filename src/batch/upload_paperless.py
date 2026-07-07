"""Batch upload all PDF documents from a folder tree to paperless."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

SPARK_ROOT = Path(__file__).resolve().parents[2]


def setup_spark() -> None:
    """Make the script runnable from any working directory."""
    os.chdir(SPARK_ROOT)
    sys.path.insert(0, str(SPARK_ROOT))

    from src.helper.register import register

    register()


def setup_logger(log_path: Path) -> logging.Logger:
    """Log to the batch log file and to the console."""
    logger = logging.getLogger("batch_upload")
    logger.setLevel(logging.INFO)

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger


def load_done(done_path: Path) -> set[str]:
    """Return the set of already processed files for resuming."""
    if not done_path.exists():
        return set()

    return set(done_path.read_text(encoding="utf-8").splitlines())


def mark_done(done_path: Path, file: Path) -> None:
    with done_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{file}\n")


def describe_extract(final) -> str:
    """Build the log text with the LLM extraction result."""
    from src.agent.constants.constants import TaskName
    from src.schema.paperless.paperless import PaperlessExtractAnswer

    extract_task = final.tasks.get(TaskName.PAPERLESS_EXTRACT)

    if not extract_task or not isinstance(
        extract_task.result, PaperlessExtractAnswer
    ):
        return "no extraction result"

    extract = extract_task.result
    tags = ", ".join(tag.name for tag in extract.tags)

    return (
        f"title='{extract.title}' | tags=[{tags}] | date={extract.date} | "
        f"correspondent='{extract.correspondent}' | "
        f"serial='{extract.serial_number}'"
    )


def collect_errors(final) -> str:
    errors = [final.error_message] if final.error_message else []

    for task in final.tasks.values():
        if task.evaluation.ok is False:
            errors.append(f"{task.node}: {task.evaluation.feedback}")

    return "; ".join(errors) or "unknown error"


def upload_file(agent, file: Path, logger: logging.Logger) -> str:
    """Upload one file and log the outcome. Returns the status."""
    from src.agent.constants.constants import TaskName
    from src.schema.agent.agent_state import PaperlessAgentState
    from src.schema.paperless.paperless import PaperlessUploadAnswer

    state = PaperlessAgentState(
        user_query="Upload the document to paperless.",
        document_path=str(file),
    )

    final = agent.run(state)

    upload_task = final.tasks.get(TaskName.PAPERLESS_UPLOAD)
    ok = bool(upload_task) and isinstance(upload_task.result, PaperlessUploadAnswer)

    if ok:
        logger.info("OK | %s | %s", file, describe_extract(final))
        return "ok"

    errors = collect_errors(final)

    if "duplicate" in errors.lower():
        logger.warning("DUPLICATE | %s | %s", file, describe_extract(final))
        return "duplicate"

    logger.error("FAILED | %s | %s | %s", file, describe_extract(final), errors)
    return "failed"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Upload all PDF documents from a folder tree to paperless."
    )
    parser.add_argument("--folder", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--log",
        default=None,
        help="Log file path. Defaults to batch_upload_<timestamp>.log.",
    )
    parser.add_argument(
        "--done-file",
        default="batch_upload_done.txt",
        help="Tracks processed files so a re-run resumes where it stopped.",
    )
    args = parser.parse_args()

    setup_spark()

    from src.agent.agent.paperless import PaperlessAgent
    from src.helper.register import get_config_value

    log_path = Path(
        args.log
        or f"batch_upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    )
    done_path = Path(args.done_file)

    logger = setup_logger(log_path)
    done = load_done(done_path)

    folder_config = args.folder or get_config_value("PAPERLESS_BATCH_UPLOAD_FOLDER")
    if not folder_config:
        logger.error(
            "No upload folder configured. Pass --folder or set PAPERLESS_BATCH_UPLOAD_FOLDER."
        )
        return 1

    folder = Path(folder_config)
    if not folder.is_dir():
        logger.error("Folder not found: %s", folder)
        return 1

    all_files = sorted(path for path in folder.rglob("*") if path.is_file())
    pdf_files = [path for path in all_files if path.suffix.lower() == ".pdf"]

    for path in all_files:
        if path.suffix.lower() != ".pdf":
            logger.warning("SKIPPED | %s | not a PDF", path)

    pending = [path for path in pdf_files if str(path) not in done]
    done_count = len(pdf_files) - len(pending)

    if args.limit is not None:
        pending = pending[: args.limit]

    logger.info(
        "Starting batch upload: %s PDFs found, %s already done, %s to upload",
        len(pdf_files),
        done_count,
        len(pending),
    )

    agent = PaperlessAgent()
    counts = {"ok": 0, "duplicate": 0, "failed": 0}

    for index, file in enumerate(pending, start=1):
        logger.info("(%s/%s) uploading %s", index, len(pending), file)

        try:
            status = upload_file(agent=agent, file=file, logger=logger)
        except Exception as exc:
            logger.error("FAILED | %s | %s: %s", file, type(exc).__name__, exc)
            status = "failed"

        counts[status] += 1

        if status in ("ok", "duplicate"):
            mark_done(done_path, file)

    logger.info(
        "Finished: %s ok, %s duplicates, %s failed (log: %s)",
        counts["ok"],
        counts["duplicate"],
        counts["failed"],
        log_path,
    )

    return 0 if counts["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
