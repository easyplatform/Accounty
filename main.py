"""FastAPI service endpoints for Spark."""

from __future__ import annotations

import os

import uvicorn
from fastapi import Depends, FastAPI, File, Form, Query, UploadFile
from fastapi.responses import StreamingResponse

from src.api.auth import AuthApiHelper
from src.api.fints import FintsApiHelper
from src.api.invoice import InvoiceApiHelper
from src.api.paperless import PaperlessApiHelper
from src.helper.register import register
from src.schema.invoice import OutgoingInvoiceRowRequest


register()

app = FastAPI(
    title="Spark Paperless API",
    dependencies=[Depends(AuthApiHelper.verify_token)],
)

fints_api = FintsApiHelper()
invoice_api = InvoiceApiHelper()
paperless_api = PaperlessApiHelper()


@app.post("/fints/update")
def update_fints_transactions() -> dict:
    """Fetch recent FinTS transactions, save them, and return all database rows."""
    return fints_api.update_transactions()


@app.post("/fints/paperless")
def update_fints_paperless(database_id: int, paperless_id: int) -> dict:
    """Attach a paperless document id to a FinTS transaction row."""
    return fints_api.update_paperless(
        database_id=database_id,
        paperless_id=paperless_id,
    )


@app.post("/paperless/upload_document")
def upload_document(document: UploadFile = File(...)) -> dict:
    """Upload a PDF and let the paperless agent extract and archive it."""
    return paperless_api.upload_document(document)


@app.post("/invoice/create")
def create_invoice(
    inputfile: UploadFile = File(...),
    invoice_number_1: str = Form(...),
    invoice_number_2: str = Form(...),
) -> StreamingResponse:
    """Create invoice PDFs from a timesheet PDF and return them as a ZIP."""
    return invoice_api.create_invoice(
        inputfile=inputfile,
        invoice_number_1=invoice_number_1,
        invoice_number_2=invoice_number_2,
    )


@app.get("/invoice/next-numbers")
def get_next_two_invoice_numbers() -> dict:
    """Return the next two outgoing invoice numbers."""
    return invoice_api.get_next_two_invoice_numbers()


@app.post("/invoice/create-row")
def create_invoice_row(row: OutgoingInvoiceRowRequest) -> dict:
    """Create one outgoing invoice ledger row."""
    return invoice_api.create_invoice_row(row)


@app.post("/invoice/assign-paperless-document")
def assign_paperless_document_to_invoice(invoice_id: str, paperless_id: int) -> dict:
    """Attach a paperless document id to every row of one invoice id."""
    return invoice_api.update_invoice_paperless_id(
        invoice_id=invoice_id,
        paperless_id=paperless_id,
    )


@app.get("/paperless/search_document")
def search_document(
    query: str | None = None,
    tag: list[str] | None = Query(default=None),
    limit: int = 25,
) -> dict:
    """Search documents by full text query and tag names."""
    return paperless_api.search_document(
        query=query,
        tag=tag,
        limit=limit,
    )


@app.get("/paperless/get_document/{document_id}")
def get_document(document_id: int) -> dict:
    """Return one document including its content and number."""
    return paperless_api.get_document(document_id)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("API_PORT", "8400")))
