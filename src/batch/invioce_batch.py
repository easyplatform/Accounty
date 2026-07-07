"""Import outgoing invoice rows from invoice.xlsx into the Hermes database."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

SPARK_ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = SPARK_ROOT / "invoice.xlsx"
SHEET = "Invoice overall"


def setup_spark() -> None:
    os.chdir(SPARK_ROOT)
    sys.path.insert(0, str(SPARK_ROOT))

    from src.helper.register import register

    register()


def read_invoice_rows(path: Path, sheet_name: str) -> list[dict[str, Any]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook[sheet_name]
    rows = sheet.iter_rows(values_only=True)

    header = [str(value).strip() if value is not None else "" for value in next(rows)]
    invoices = []

    for values in rows:
        row = {
            column: values[index] if index < len(values) else None
            for index, column in enumerate(header)
            if column
        }
        if row.get("ID"):
            invoices.append(row)

    workbook.close()
    return invoices


setup_spark()

from src.database.invoice import OutgoingInvoiceStore

rows = read_invoice_rows(WORKBOOK, SHEET)
print(f"Loaded {len(rows)} invoice rows from {WORKBOOK}")

store = OutgoingInvoiceStore()
result = store.save_invoices(rows)

print(f"Inserted: {result.inserted}")
print(f"Existing: {result.existing}")
print(f"Updated: {result.updated}")
print(f"Next invoice id: {store.next_invoice_id()}")
