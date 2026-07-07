from __future__ import annotations

import json
from datetime import date
from hashlib import sha256
from typing import Any, Iterable, Mapping

from sqlalchemy import Date, Float, Integer, String, Text, select
from sqlalchemy.dialects.postgresql import JSONB, insert as postgres_insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from src.database.base import DatabaseStore, TimestampMixin
from src.schema.fin.fin import RowSaveState, SaveTransactionsResult, Transaction, TransactionInput


class FinBase(DeclarativeBase):
    pass


class FinTransaction(TimestampMixin, FinBase):
    __tablename__ = "fin_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    account_iban: Mapped[str | None] = mapped_column(String(34), index=True)
    account_blz: Mapped[str | None] = mapped_column(String(16), index=True)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    purpose: Mapped[str | None] = mapped_column(Text)
    applicant_name: Mapped[str | None] = mapped_column(Text)
    applicant_bin: Mapped[str | None] = mapped_column(String(64))
    applicant_iban: Mapped[str | None] = mapped_column(String(34))
    end_to_end_reference: Mapped[str | None] = mapped_column(String(140))
    additional_purpose: Mapped[str | None] = mapped_column(Text)

    paperless_doc_id: Mapped[int | None] = mapped_column(Integer)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class FinTransactionStore(DatabaseStore):
    """Class-based PostgreSQL interface for FinTS transactions."""

    db_env_prefix = "FINTS"
    model_base = FinBase

    def create_tables(self) -> None:
        super().create_tables()
        self._add_missing_account_columns()

    def save_transactions(
        self,
        transactions: Iterable[TransactionInput] | TransactionInput,
        paperless_doc_id: int | None = None,
    ) -> SaveTransactionsResult:
        inserted = 0
        existing = 0
        updated = 0
        ids: list[int] = []

        with self.session_factory() as session:
            for transaction in self._iter_transactions(transactions):
                row_id = self._insert_transaction(session, transaction, paperless_doc_id)

                if row_id.inserted:
                    inserted += 1
                else:
                    existing += 1
                    if row_id.updated:
                        updated += 1

                ids.append(row_id.id)

            session.commit()

        return SaveTransactionsResult(inserted=inserted, existing=existing, updated=updated, ids=ids)

    def transaction_exists(self, transaction: TransactionInput) -> bool:
        normalized = self._normalize_transaction(transaction)

        with self.session_factory() as session:
            statement = select(FinTransaction.id).where(
                FinTransaction.transaction_hash == normalized["transaction_hash"]
            )
            return session.scalar(statement) is not None

    def list_transactions(self) -> list[dict[str, Any]]:
        with self.session_factory() as session:
            rows = session.scalars(select(FinTransaction).order_by(FinTransaction.id)).all()
            return [self._row_to_dict(row) for row in rows]

    def update_paperless_doc_id(self, database_id: int, paperless_id: int) -> bool:
        with self.session_factory() as session:
            row = session.get(FinTransaction, database_id)
            if row is None:
                return False

            row.paperless_doc_id = paperless_id
            session.commit()
            return True

    def _insert_transaction(
        self,
        session: Session,
        transaction: TransactionInput,
        paperless_doc_id: int | None,
    ) -> RowSaveState:
        values = self._normalize_transaction(transaction, paperless_doc_id)
        insert_statement = (
            postgres_insert(FinTransaction)
            .values(**values)
            .on_conflict_do_nothing(index_elements=[FinTransaction.transaction_hash])
            .returning(FinTransaction.id)
        )

        inserted_id = session.scalar(insert_statement)
        if inserted_id is not None:
            return RowSaveState(id=inserted_id, inserted=True, updated=False)

        existing = session.scalar(
            select(FinTransaction).where(FinTransaction.transaction_hash == values["transaction_hash"])
        )
        if existing is None:
            raise RuntimeError("Transaction insert conflicted, but the existing row could not be loaded.")

        updated = False
        if paperless_doc_id is not None and existing.paperless_doc_id is None:
            existing.paperless_doc_id = paperless_doc_id
            updated = True

        return RowSaveState(id=existing.id, inserted=False, updated=updated)

    def _normalize_transaction(
        self,
        transaction: TransactionInput,
        paperless_doc_id: int | None = None,
    ) -> dict[str, Any]:
        raw_data = self._json_safe(self._load_transaction_data(transaction))
        model = Transaction.model_validate(raw_data)
        model_data = model.model_dump(mode="json")

        return {
            "transaction_hash": self._make_transaction_hash({**raw_data, **model_data}),
            "account_iban": model.account_iban,
            "account_blz": model.account_blz,
            "amount": float(model.amount),
            "currency": model.currency,
            "date": model.date,
            "purpose": model.purpose,
            "applicant_name": model.applicant_name,
            "applicant_bin": model.applicant_bin,
            "applicant_iban": model.applicant_iban,
            "end_to_end_reference": model.end_to_end_reference,
            "additional_purpose": model.additional_purpose,
            "paperless_doc_id": paperless_doc_id,
            "raw_data": raw_data,
        }

    def _add_missing_account_columns(self) -> None:
        statements = (
            "ALTER TABLE fin_transactions ADD COLUMN IF NOT EXISTS account_iban VARCHAR(34)",
            "ALTER TABLE fin_transactions ADD COLUMN IF NOT EXISTS account_blz VARCHAR(16)",
            "CREATE INDEX IF NOT EXISTS ix_fin_transactions_account_iban ON fin_transactions (account_iban)",
            "CREATE INDEX IF NOT EXISTS ix_fin_transactions_account_blz ON fin_transactions (account_blz)",
        )

        self.execute_ddl(statements)

    @classmethod
    def _make_transaction_hash(cls, data: Mapping[str, Any]) -> str:
        normalized = cls._json_safe(data)
        normalized.pop("paperless_doc_id", None)

        amount = normalized.get("amount")
        if isinstance(amount, Mapping):
            normalized["amount"] = {
                **amount,
                "amount": round(cls._amount_to_float(amount.get("amount")), 2),
            }
        elif amount is not None:
            normalized["amount"] = round(cls._amount_to_float(amount), 2)

        stable_json = json.dumps(normalized, sort_keys=True, separators=(",", ":"), default=str)
        return sha256(stable_json.encode("utf-8")).hexdigest()

    @classmethod
    def _iter_transactions(
        cls,
        transactions: Iterable[TransactionInput] | TransactionInput,
    ) -> Iterable[TransactionInput]:
        if isinstance(transactions, str):
            parsed = json.loads(transactions)
            if isinstance(parsed, list):
                yield from parsed
                return
            if isinstance(parsed, dict) and isinstance(parsed.get("transactions"), list):
                yield from parsed["transactions"]
                return
            yield parsed
            return

        if isinstance(transactions, Transaction) or isinstance(transactions, Mapping):
            yield transactions
            return

        yield from transactions

    @classmethod
    def _load_transaction_data(cls, transaction: TransactionInput) -> dict[str, Any]:
        if isinstance(transaction, Transaction):
            return transaction.model_dump(mode="json")
        if isinstance(transaction, str):
            parsed = json.loads(transaction)
            if not isinstance(parsed, dict):
                raise ValueError("Each transaction JSON item must be an object.")
            return parsed
        return dict(transaction)

    @staticmethod
    def _amount_to_float(value: Any) -> float:
        if value is None:
            raise ValueError("Transaction amount is required.")
        if isinstance(value, int | float):
            return float(value)

        amount = str(value).strip().replace(" ", "")
        if "," in amount and "." not in amount:
            amount = amount.replace(",", ".")
        return float(amount)

    @staticmethod
    def _row_to_dict(row: FinTransaction) -> dict[str, Any]:
        return {
            "id": row.id,
            "account_iban": row.account_iban,
            "account_blz": row.account_blz,
            "amount": row.amount,
            "currency": row.currency,
            "date": row.date.isoformat(),
            "purpose": row.purpose,
            "applicant_name": row.applicant_name,
            "applicant_bin": row.applicant_bin,
            "applicant_iban": row.applicant_iban,
            "end_to_end_reference": row.end_to_end_reference,
            "additional_purpose": row.additional_purpose,
            "paperless_doc_id": row.paperless_doc_id,
            "created_at": FinTransactionStore._timestamp(row.created_at),
            "updated_at": FinTransactionStore._timestamp(row.updated_at),
        }
