from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable, Mapping

from sqlalchemy import Boolean, Integer, Numeric, String, func, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from src.database.base import DatabaseStore, TimestampMixin


class InvoiceBase(DeclarativeBase):
    pass


class OutgoingInvoice(TimestampMixin, InvoiceBase):
    """Outgoing invoice or credit-note ledger row.

    Columns mirror the root ``invoice.xlsx`` workbook, with the extra
    ``paperless_id`` requested for linking to the document archive.
    """

    __tablename__ = "outgoing_invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sequence_number: Mapped[int | None] = mapped_column(Integer, unique=True, index=True)
    invoice_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    billing_month: Mapped[str | None] = mapped_column(String(32))
    billing_year: Mapped[int | None] = mapped_column(Integer)
    net: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    gross: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    paid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recipient: Mapped[str | None] = mapped_column(String(255))
    project: Mapped[str | None] = mapped_column(String(255))
    consultant: Mapped[str | None] = mapped_column(String(255))
    tax: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    with_tax: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    branch: Mapped[str | None] = mapped_column(String(255))
    paperless_id: Mapped[int | None] = mapped_column(Integer, index=True)


OutgoingInvoiceInput = OutgoingInvoice | Mapping[str, Any] | str


@dataclass(frozen=True)
class RowSaveState:
    id: int
    inserted: bool
    updated: bool


@dataclass(frozen=True)
class SaveOutgoingInvoicesResult:
    inserted: int = 0
    existing: int = 0
    updated: int = 0
    ids: list[int] = field(default_factory=list)


class OutgoingInvoiceStore(DatabaseStore):
    """PostgreSQL store for outgoing invoices and credit notes."""

    db_env_prefix = "HERMES"
    model_base = InvoiceBase

    FIELD_ALIASES = {
        "sequence_number": ("sequence_number", "number", "#"),
        "invoice_id": ("invoice_id", "invoice_number", "credit_note_id", "ID"),
        "billing_month": ("billing_month", "Billing Month"),
        "billing_year": ("billing_year", "Billing Year"),
        "net": ("net", "Net"),
        "gross": ("gross", "Gross"),
        "paid": ("paid", "payed", "payed?", "paid?"),
        "recipient": ("recipient", "Recipient"),
        "project": ("project", "Project"),
        "consultant": ("consultant", "Consultant"),
        "tax": ("tax", "Tax"),
        "with_tax": ("with_tax", "with tax", "with_tax", "with-tax"),
        "branch": ("branch", "Branch"),
        "paperless_id": ("paperless_id", "paperless_doc_id", "paperless_id"),
    }

    def create_tables(self) -> None:
        super().create_tables()
        self.execute_ddl(
            (
                "ALTER TABLE outgoing_invoices DROP CONSTRAINT IF EXISTS outgoing_invoices_invoice_id_key",
                "DROP INDEX IF EXISTS ix_outgoing_invoices_invoice_id",
                "CREATE INDEX IF NOT EXISTS ix_outgoing_invoices_invoice_id ON outgoing_invoices (invoice_id)",
                "CREATE UNIQUE INDEX IF NOT EXISTS ux_outgoing_invoices_sequence_number ON outgoing_invoices (sequence_number)",
            )
        )

    def save_invoices(
        self,
        invoices: Iterable[OutgoingInvoiceInput] | OutgoingInvoiceInput,
    ) -> SaveOutgoingInvoicesResult:
        inserted = 0
        existing = 0
        updated = 0
        ids: list[int] = []

        with self.session_factory() as session:
            for invoice in self._iter_invoices(invoices):
                row_state = self._insert_or_update_invoice(session, invoice)

                if row_state.inserted:
                    inserted += 1
                else:
                    existing += 1
                    if row_state.updated:
                        updated += 1

                ids.append(row_state.id)

            session.commit()

        return SaveOutgoingInvoicesResult(
            inserted=inserted,
            existing=existing,
            updated=updated,
            ids=ids,
        )

    def save_invoice(self, invoice: OutgoingInvoiceInput) -> RowSaveState:
        with self.session_factory() as session:
            row_state = self._insert_or_update_invoice(session, invoice)
            session.commit()
            return row_state

    def add_invoice(
        self,
        invoice: Mapping[str, Any],
        prefix: str = "INV",
        width: int = 6,
    ) -> dict[str, Any]:
        """Add a new invoice row and assign the next invoice id."""

        return self._add_new_row(invoice=invoice, prefix=prefix, width=width)

    def add_invoice_lines(
        self,
        invoices: Iterable[Mapping[str, Any]],
        prefix: str = "INV",
        width: int = 6,
    ) -> list[dict[str, Any]]:
        """Add multiple rows for one new invoice and assign one invoice id."""

        return self._add_new_rows(invoices=invoices, prefix=prefix, width=width)

    def add_credit_note(
        self,
        credit_note: Mapping[str, Any],
        prefix: str = "CN",
        width: int = 6,
    ) -> dict[str, Any]:
        """Add a new credit-note row and assign the next credit-note id."""

        return self._add_new_row(invoice=credit_note, prefix=prefix, width=width)

    def add_credit_note_lines(
        self,
        credit_notes: Iterable[Mapping[str, Any]],
        prefix: str = "CN",
        width: int = 6,
    ) -> list[dict[str, Any]]:
        """Add multiple rows for one new credit note and assign one credit-note id."""

        return self._add_new_rows(invoices=credit_notes, prefix=prefix, width=width)

    def get(self, invoice_id: str) -> list[dict[str, Any]]:
        with self.session_factory() as session:
            rows = session.scalars(
                select(OutgoingInvoice).where(OutgoingInvoice.invoice_id == invoice_id)
            ).all()
            return [self._row_to_dict(row) for row in rows]

    def list_invoices(self) -> list[dict[str, Any]]:
        with self.session_factory() as session:
            rows = session.scalars(
                select(OutgoingInvoice).order_by(
                    OutgoingInvoice.billing_year,
                    OutgoingInvoice.sequence_number,
                    OutgoingInvoice.invoice_id,
                )
            ).all()
            return [self._row_to_dict(row) for row in rows]

    def update_paperless_id(self, invoice_id: str, paperless_id: int) -> bool:
        return self.update_invoice_id_with_paperless_id(
            invoice_id=invoice_id,
            paperless_id=paperless_id,
        ) > 0

    def update_invoice_id_with_paperless_id(
        self,
        invoice_id: str,
        paperless_id: int,
    ) -> int:
        """Set paperless_id on every row that belongs to an invoice id."""

        with self.session_factory() as session:
            rows = session.scalars(
                select(OutgoingInvoice).where(OutgoingInvoice.invoice_id == invoice_id)
            ).all()
            if not rows:
                return 0

            for row in rows:
                row.paperless_id = paperless_id

            session.commit()
            return len(rows)

    def get_next_two_invoice_numbers(
        self,
        prefix: str = "INV",
        width: int = 6,
    ) -> list[str]:
        """Return the next two invoice-number labels."""

        return self.next_invoice_ids(count=2, prefix=prefix, width=width)

    def next_invoice_id(self, prefix: str = "INV", width: int = 6) -> str:
        """Return the next invoice id after the highest stored id for a prefix."""

        return self.next_invoice_ids(count=1, prefix=prefix, width=width)[0]

    def next_invoice_ids(
        self,
        count: int,
        prefix: str = "INV",
        width: int = 6,
    ) -> list[str]:
        """Return the next invoice ids after the highest stored id for a prefix."""

        if count < 1:
            raise ValueError("count must be at least 1.")

        with self.session_factory() as session:
            max_number = self._max_invoice_number(session, prefix=prefix)

        return [
            f"{prefix}{number:0{width}d}"
            for number in range(max_number + 1, max_number + count + 1)
        ]

    def next_credit_note_id(self, prefix: str = "CN", width: int = 6) -> str:
        """Return the next credit-note id after the highest stored id for a prefix."""

        return self.next_invoice_id(prefix=prefix, width=width)

    def next_credit_note_ids(
        self,
        count: int,
        prefix: str = "CN",
        width: int = 6,
    ) -> list[str]:
        """Return the next credit-note ids after the highest stored id for a prefix."""

        return self.next_invoice_ids(count=count, prefix=prefix, width=width)

    def _insert_or_update_invoice(
        self,
        session: Session,
        invoice: OutgoingInvoiceInput,
    ) -> RowSaveState:
        values = self._normalize_invoice(invoice)
        if values["sequence_number"] is None:
            values["sequence_number"] = self._next_sequence_number(session)

        insert_statement = (
            postgres_insert(OutgoingInvoice)
            .values(**values)
            .on_conflict_do_nothing(index_elements=[OutgoingInvoice.sequence_number])
            .returning(OutgoingInvoice.id)
        )

        inserted_id = session.scalar(insert_statement)
        if inserted_id is not None:
            return RowSaveState(id=inserted_id, inserted=True, updated=False)

        existing = session.scalar(
            select(OutgoingInvoice).where(
                OutgoingInvoice.sequence_number == values["sequence_number"]
            )
        )
        if existing is None:
            raise RuntimeError("Invoice insert conflicted, but the existing row could not be loaded.")

        updated = self._update_existing_invoice(existing, values)
        return RowSaveState(id=existing.id, inserted=False, updated=updated)

    def _add_new_row(
        self,
        invoice: Mapping[str, Any],
        prefix: str,
        width: int,
    ) -> dict[str, Any]:
        data = dict(invoice)

        with self.session_factory() as session:
            if not self._value(data, "invoice_id"):
                data["invoice_id"] = self._next_invoice_id(session, prefix=prefix, width=width)
            if self._value(data, "sequence_number") is None:
                data["sequence_number"] = self._next_sequence_number(session)

            row = OutgoingInvoice(**self._normalize_invoice(data))
            session.add(row)
            session.commit()
            session.refresh(row)
            return self._row_to_dict(row)

    def _add_new_rows(
        self,
        invoices: Iterable[Mapping[str, Any]],
        prefix: str,
        width: int,
    ) -> list[dict[str, Any]]:
        rows = [dict(invoice) for invoice in invoices]
        if not rows:
            raise ValueError("At least one invoice row is required.")

        with self.session_factory() as session:
            invoice_id = self._shared_invoice_id(
                rows=rows,
                fallback=self._next_invoice_id(session, prefix=prefix, width=width),
            )
            sequence_number = self._next_sequence_number(session)
            created = []

            for data in rows:
                data["invoice_id"] = invoice_id
                if self._value(data, "sequence_number") is None:
                    data["sequence_number"] = sequence_number
                    sequence_number += 1

                row = OutgoingInvoice(**self._normalize_invoice(data))
                session.add(row)
                created.append(row)

            session.commit()

            result = []
            for row in created:
                session.refresh(row)
                result.append(self._row_to_dict(row))

            return result

    def _shared_invoice_id(self, rows: list[Mapping[str, Any]], fallback: str) -> str:
        invoice_ids = {
            invoice_id
            for row in rows
            if (invoice_id := self._to_text(self._value(row, "invoice_id")))
        }

        if len(invoice_ids) > 1:
            raise ValueError("All rows for one invoice must use the same invoice_id.")

        return next(iter(invoice_ids), fallback)

    def _next_invoice_id(self, session: Session, prefix: str, width: int) -> str:
        next_number = self._max_invoice_number(session, prefix=prefix) + 1
        return f"{prefix}{next_number:0{width}d}"

    def _max_invoice_number(self, session: Session, prefix: str) -> int:
        pattern = re.compile(rf"^{re.escape(prefix)}(\d+)$")
        invoice_ids = session.scalars(
            select(OutgoingInvoice.invoice_id).where(
                OutgoingInvoice.invoice_id.like(f"{prefix}%")
            )
        ).all()

        max_number = 0
        for invoice_id in invoice_ids:
            match = pattern.match(invoice_id)
            if match:
                max_number = max(max_number, int(match.group(1)))

        return max_number

    def _next_sequence_number(self, session: Session) -> int:
        max_sequence = session.scalar(select(func.max(OutgoingInvoice.sequence_number)))
        return (max_sequence or 0) + 1

    def _update_existing_invoice(
        self,
        row: OutgoingInvoice,
        values: Mapping[str, Any],
    ) -> bool:
        updated = False

        for key, value in values.items():
            if self._values_equal(getattr(row, key), value):
                continue

            setattr(row, key, value)
            updated = True

        return updated

    def _normalize_invoice(self, invoice: OutgoingInvoiceInput) -> dict[str, Any]:
        data = self._load_invoice_data(invoice)
        values = {
            "sequence_number": self._to_int(self._value(data, "sequence_number")),
            "invoice_id": self._required_text(data, "invoice_id"),
            "billing_month": self._to_text(self._value(data, "billing_month")),
            "billing_year": self._to_int(self._value(data, "billing_year")),
            "net": self._to_decimal(self._value(data, "net")),
            "gross": self._to_decimal(self._value(data, "gross")),
            "paid": self._to_bool(self._value(data, "paid")),
            "recipient": self._to_text(self._value(data, "recipient")),
            "project": self._to_text(self._value(data, "project")),
            "consultant": self._to_text(self._value(data, "consultant")),
            "tax": self._to_decimal(self._value(data, "tax")),
            "with_tax": self._to_bool(self._value(data, "with_tax")),
            "branch": self._to_text(self._value(data, "branch")),
            "paperless_id": self._to_int(self._value(data, "paperless_id")),
        }

        if values["with_tax"] is False and values["tax"] not in (None, Decimal("0.00")):
            values["with_tax"] = True

        return values

    @classmethod
    def _iter_invoices(
        cls,
        invoices: Iterable[OutgoingInvoiceInput] | OutgoingInvoiceInput,
    ) -> Iterable[OutgoingInvoiceInput]:
        if isinstance(invoices, str):
            parsed = json.loads(invoices)
            if isinstance(parsed, list):
                yield from parsed
                return
            if isinstance(parsed, dict) and isinstance(parsed.get("invoices"), list):
                yield from parsed["invoices"]
                return
            yield parsed
            return

        if isinstance(invoices, OutgoingInvoice) or isinstance(invoices, Mapping):
            yield invoices
            return

        yield from invoices

    @classmethod
    def _load_invoice_data(cls, invoice: OutgoingInvoiceInput) -> dict[str, Any]:
        if isinstance(invoice, OutgoingInvoice):
            return cls._row_to_dict(invoice)
        if isinstance(invoice, str):
            parsed = json.loads(invoice)
            if not isinstance(parsed, dict):
                raise ValueError("Each invoice JSON item must be an object.")
            return parsed
        return dict(invoice)

    @classmethod
    def _value(cls, data: Mapping[str, Any], field_name: str) -> Any:
        for alias in cls.FIELD_ALIASES[field_name]:
            if alias in data:
                return data[alias]
        return None

    @classmethod
    def _required_text(cls, data: Mapping[str, Any], field_name: str) -> str:
        value = cls._to_text(cls._value(data, field_name))
        if not value:
            raise ValueError(f"{field_name} is required.")
        return value

    @staticmethod
    def _to_text(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _to_int(value: Any) -> int | None:
        if value is None or value == "":
            return None
        if isinstance(value, int):
            return value
        return int(float(str(value).strip().replace(",", ".")))

    @staticmethod
    def _to_decimal(value: Any) -> Decimal | None:
        if value is None or value == "":
            return None
        try:
            amount = str(value).strip().replace(" ", "")
            if "," in amount and "." not in amount:
                amount = amount.replace(",", ".")
            return Decimal(amount).quantize(Decimal("0.01"))
        except InvalidOperation as exc:
            raise ValueError(f"Invalid decimal amount: {value}") from exc

    @staticmethod
    def _to_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if value is None or value == "":
            return False

        text = str(value).strip().lower()
        if text in {"yes", "y", "true", "1", "paid", "payed"}:
            return True
        if text in {"no", "n", "false", "0", "unpaid", "open"}:
            return False

        raise ValueError(f"Invalid boolean value: {value}")

    @staticmethod
    def _values_equal(left: Any, right: Any) -> bool:
        if isinstance(left, Decimal) or isinstance(right, Decimal):
            return OutgoingInvoiceStore._to_decimal(left) == OutgoingInvoiceStore._to_decimal(right)
        return left == right

    @staticmethod
    def _row_to_dict(row: OutgoingInvoice) -> dict[str, Any]:
        return {
            "id": row.id,
            "sequence_number": row.sequence_number,
            "invoice_id": row.invoice_id,
            "billing_month": row.billing_month,
            "billing_year": row.billing_year,
            "net": str(row.net) if row.net is not None else None,
            "gross": str(row.gross) if row.gross is not None else None,
            "paid": row.paid,
            "recipient": row.recipient,
            "project": row.project,
            "consultant": row.consultant,
            "tax": str(row.tax) if row.tax is not None else None,
            "with_tax": row.with_tax,
            "branch": row.branch,
            "paperless_id": row.paperless_id,
            "created_at": OutgoingInvoiceStore._timestamp(row.created_at),
            "updated_at": OutgoingInvoiceStore._timestamp(row.updated_at),
        }
