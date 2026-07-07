from __future__ import annotations

import tempfile
import traceback
from pathlib import Path
from typing import Any

from fastapi import HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from src.agent.agent.invoice import InvoiceAgent
from src.database.invoice import OutgoingInvoiceStore
from src.helper.filesystem import FileSystemHelper
from src.schema.agent.agent_state import InvoiceAgentState
from src.schema.invoice import OutgoingInvoiceRowRequest


class InvoiceApiHelper:
    """Endpoint logic for invoice PDF creation."""

    def get_next_two_invoice_numbers(self) -> dict:
        store = OutgoingInvoiceStore()
        invoice_numbers = store.get_next_two_invoice_numbers()

        return {
            "ok": True,
            "invoice_numbers": invoice_numbers,
        }

    def create_invoice_row(self, row: OutgoingInvoiceRowRequest) -> dict:
        store = OutgoingInvoiceStore()
        invoice = store.add_invoice(self._request_data(row))

        return {
            "ok": True,
            "invoice": invoice,
        }

    def update_invoice_paperless_id(self, invoice_id: str, paperless_id: int) -> dict:
        store = OutgoingInvoiceStore()
        updated = store.update_invoice_id_with_paperless_id(
            invoice_id=invoice_id,
            paperless_id=paperless_id,
        )

        return {
            "ok": updated > 0,
            "invoice_id": invoice_id,
            "paperless_id": paperless_id,
            "updated": updated,
        }

    def create_invoice(
        self,
        inputfile: UploadFile,
        invoice_number_1: str,
        invoice_number_2: str,
    ) -> StreamingResponse:
        stage = "validate upload"
        file_context = {
            "upload_filename": inputfile.filename,
            "content_type": inputfile.content_type,
            "invoice_number_1": invoice_number_1,
            "invoice_number_2": invoice_number_2,
        }

        try:
            filename = self._validate_pdf_upload(inputfile, default_filename="timesheet.pdf")
            file_context["saved_filename"] = filename
            agent = InvoiceAgent()

            with tempfile.TemporaryDirectory(prefix="spark_invoice_") as folder:
                work_dir = Path(folder)
                input_path = work_dir / filename
                output_dir = work_dir / "output"
                file_context["temp_folder"] = str(work_dir)
                file_context["input_path"] = str(input_path)
                file_context["output_dir"] = str(output_dir)

                stage = "save uploaded timesheet"
                file_context["input_size_bytes"] = self._save_pdf_upload(inputfile, input_path)
                file_context["input_exists"] = input_path.is_file()

                stage = "run invoice agent"
                final = agent.run(
                    InvoiceAgentState(
                        user_query="Create invoice PDFs from the uploaded timesheet.",
                        document_path=str(input_path),
                        next_invoice_numbers=[invoice_number_1, invoice_number_2],
                        output_dir=str(output_dir),
                    )
                )
                file_context["agent_result"] = final.result
                file_context["invoice_pdfs"] = final.invoice_pdfs
                file_context["invoice_summary_count"] = len(final.invoice_summaries)
                file_context["output_dir_exists"] = output_dir.is_dir()
                file_context["output_dir_files"] = (
                    sorted(path.name for path in output_dir.iterdir())
                    if output_dir.is_dir()
                    else []
                )

                stage = "build invoice zip"
                archive = self._build_invoice_zip(final)
                file_context["zip_size_bytes"] = archive.getbuffer().nbytes

            return StreamingResponse(
                archive,
                media_type="application/zip",
                headers={
                    "Content-Disposition": 'attachment; filename="invoices.zip"',
                },
            )

        except HTTPException as exc:
            if exc.status_code >= 500:
                detail = exc.detail if isinstance(exc.detail, dict) else {"error": exc.detail}
                detail.setdefault("message", "Invoice creation failed.")
                detail.setdefault("stage", stage)
                detail["file_context"] = file_context
                print(
                    f"Invoice creation HTTP failure during {stage}: {detail}",
                    flush=True,
                )
                raise HTTPException(status_code=exc.status_code, detail=detail) from exc

            raise
        except Exception as exc:
            trace = traceback.format_exc()
            print(f"Invoice creation failed during {stage}: {exc}\n{trace}", flush=True)
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Invoice creation failed.",
                    "stage": stage,
                    "error_type": exc.__class__.__name__,
                    "error": str(exc),
                    "file_context": file_context,
                    "traceback": trace,
                },
            ) from exc

    def _build_invoice_zip(self, final: InvoiceAgentState):
        if not final.invoice_pdfs:
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Invoice generation failed.",
                    "stage": "build invoice zip",
                    "error_type": "MissingGeneratedInvoices",
                    "error": "The invoice agent did not return any generated PDF paths.",
                    "result": final.result,
                    "errors": self.workflow_errors(final),
                    "tasks": {
                        str(name): {
                            "description": task.description,
                            "node": str(task.node) if task.node else None,
                            "evaluation_ok": task.evaluation.ok,
                            "evaluation_feedback": task.evaluation.feedback,
                        }
                        for name, task in final.tasks.items()
                    },
                },
            )

        files = []
        for pdf_path in final.invoice_pdfs:
            path = Path(pdf_path)
            if not path.is_file():
                raise HTTPException(
                    status_code=500,
                    detail={
                        "message": "Invoice ZIP creation failed.",
                        "stage": "build invoice zip",
                        "error_type": "GeneratedPdfMissing",
                        "error": f"Generated invoice PDF not found: {path}",
                        "pdf_path": str(path),
                        "result": final.result,
                    },
                )
            files.append((path, path.name))

        return FileSystemHelper.build_zip_bytes(
            files=files,
            json_files={
                "invoice_result.json": {
                    "result": final.result,
                    "summaries": [
                        summary.model_dump() for summary in final.invoice_summaries
                    ],
                },
            },
        )

    @staticmethod
    def workflow_errors(final: InvoiceAgentState) -> list[str]:
        errors = [final.error_message] if final.error_message else []

        for task in final.tasks.values():
            if task.evaluation.ok is False:
                errors.append(f"{task.node}: {task.evaluation.feedback}")

        return errors

    @staticmethod
    def _validate_pdf_upload(file: UploadFile, default_filename: str) -> str:
        filename = FileSystemHelper.upload_filename(file.filename, default_filename)
        try:
            return FileSystemHelper.require_extension(filename, ".pdf")
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail="Only PDF documents are accepted.",
            ) from exc

    @staticmethod
    def _save_pdf_upload(file: UploadFile, path: Path) -> int:
        size = FileSystemHelper.save_upload_file(file, path)
        if size > 0:
            return size

        raise HTTPException(
            status_code=400,
            detail={
                "message": "Uploaded PDF is empty.",
                "filename": path.name,
                "saved_path": str(path),
            },
        )

    @staticmethod
    def _request_data(row: OutgoingInvoiceRowRequest) -> dict[str, Any]:
        return {
            key: value
            for key, value in row.model_dump(exclude_none=True).items()
            if value is not None
        }
