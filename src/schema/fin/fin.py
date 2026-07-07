from __future__ import annotations

import ast
import json
from datetime import date
from decimal import Decimal
from typing import Any, Mapping

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator


def _split_amount_currency(value: Any) -> tuple[Any, str | None]:
    if isinstance(value, Mapping):
        return value.get("amount"), value.get("currency")

    if isinstance(value, list | tuple) and value:
        currency = str(value[1]) if len(value) > 1 and value[1] is not None else None
        return value[0], currency

    if isinstance(value, str) and value.strip().startswith("["):
        parsed = ast.literal_eval(value)
        if isinstance(parsed, list | tuple) and parsed:
            currency = str(parsed[1]) if len(parsed) > 1 and parsed[1] is not None else None
            return parsed[0], currency

    return value, None


class Transaction(BaseModel):
    account_iban: str | None = None
    account_blz: str | None = None
    amount: float
    currency: str
    date: date
    purpose: str | None = None
    applicant_name: str | None = None
    applicant_bin: str | None = None
    applicant_iban: str | None = None
    end_to_end_reference: str | None = None
    additional_purpose: str | None = None

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    @model_validator(mode="before")
    @classmethod
    def flatten_input(cls, data: Any) -> dict[str, Any]:
        if isinstance(data, str):
            data = json.loads(data)

        amount, currency = _split_amount_currency(data.get("amount"))
        data = {**data, "amount": amount}
        if currency:
            data.setdefault("currency", currency)

        return data

    @field_validator("amount", mode="before")
    @classmethod
    def normalize_amount(cls, value: Any) -> float:
        if value is None:
            raise ValueError("Transaction amount is required.")
        if isinstance(value, int | float):
            return float(value)

        amount = str(value).strip().replace(" ", "")
        if "," in amount and "." not in amount:
            amount = amount.replace(",", ".")
        return float(amount)


TransactionInput = Transaction | Mapping[str, Any] | str


class SaveTransactionsResult(BaseModel):
    inserted: int = 0
    existing: int = 0
    updated: int = 0
    ids: list[int] = Field(default_factory=list)


class RowSaveState(BaseModel):
    id: int
    inserted: bool
    updated: bool


class Balance(BaseModel):
    amount: float
    currency: str | None = None
    date: date

    model_config = ConfigDict(extra="ignore")

    @model_validator(mode="before")
    @classmethod
    def flatten_amount(cls, data: Any) -> dict[str, Any]:
        if isinstance(data, str):
            data = json.loads(data)

        amount, currency = _split_amount_currency(data.get("amount"))
        data["amount"] = amount
        if currency:
            data["currency"] = data.get("currency") or currency

        return data


class Account(BaseModel):
    iban: str
    bic: str
    accountnumber: str
    subaccount: str | None = None
    blz: str

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    @field_validator("iban", "bic", "accountnumber", "blz", mode="before")
    @classmethod
    def _strip(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value

    @classmethod
    def from_sepa(cls, sepa: Any) -> Account:
        if hasattr(sepa, "_asdict"):
            return cls.model_validate(sepa._asdict())
        if isinstance(sepa, str):
            return cls.model_validate_json(sepa)
        if isinstance(sepa, Mapping):
            return cls.model_validate(dict(sepa))
        return cls.model_validate(sepa)


class MoneyTransfer(BaseModel):
    recipient_name: str = Field(
        validation_alias=AliasChoices("recipient_name", "receiver_name", "receiver", "name"),
    )
    recipient_iban: str = Field(
        validation_alias=AliasChoices("recipient_iban", "receiver_iban", "iban"),
    )
    recipient_bic: str | None = Field(
        default=None,
        validation_alias=AliasChoices("recipient_bic", "receiver_bic", "bic"),
    )
    amount: Decimal
    purpose: str = Field(
        validation_alias=AliasChoices("purpose", "reason", "description"),
    )
    currency: str = "EUR"
    sender_name: str | None = Field(
        default=None,
        validation_alias=AliasChoices("sender_name", "account_name"),
    )
    instant_payment: bool = False
    end_to_end_reference: str = Field(
        default="NOTPROVIDED",
        validation_alias=AliasChoices("end_to_end_reference", "endtoend_id"),
    )

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    @field_validator("amount", mode="before")
    @classmethod
    def normalize_amount(cls, value: Any) -> Decimal:
        if value is None:
            raise ValueError("Transfer amount is required.")
        if isinstance(value, Decimal):
            normalized = value
        else:
            amount = str(value).strip().replace(" ", "")
            if "," in amount and "." not in amount:
                amount = amount.replace(",", ".")
            normalized = Decimal(amount)

        if normalized <= 0:
            raise ValueError("Transfer amount must be greater than zero.")
        return normalized

    @field_validator("recipient_iban", "recipient_bic", mode="before")
    @classmethod
    def normalize_bank_id(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.replace(" ", "").upper()
        return value

    @field_validator("currency")
    @classmethod
    def only_eur(cls, value: str) -> str:
        currency = value.upper()
        if currency != "EUR":
            raise ValueError("Only EUR transfers are supported by this FinTS helper.")
        return currency
