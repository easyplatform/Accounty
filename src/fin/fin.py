from __future__ import annotations

import datetime
from typing import Any, Iterable

from fints.camt_parser import camt053_to_dict
from fints.client import FinTS3PinTanClient, NeedTANResponse
from fints.hhd.flicker import terminal_flicker_unix
from fints.models import SEPAAccount, Transaction as FinTSTransaction
from fints.utils import minimal_interactive_cli_bootstrap
import mt940

from src.helper.register import get_required_config_value
from src.schema.fin.fin import Account, Balance, Transaction


class FinTS_Exception(Exception):
    pass


class FinTS_Wrapper:
    def __init__(self, iban: str):
        self.blz = get_required_config_value("FIN_BLZ")
        self.user = get_required_config_value("FIN_LOGIN")
        self.pwd = get_required_config_value("FIN_PWD")
        self.endpoint = get_required_config_value("FIN_ENDPOINT")
        self.product_id = get_required_config_value("FIN_PRODUCT_ID")
        self.iban = iban
        self.encoder = mt940.json.JSONEncoder()

    def get_10_day_transactions(self) -> list[dict[str, Any]]:
        end_date = datetime.date.today()
        start_date = end_date - datetime.timedelta(days=10)
        return self.get_transactions(start_date=start_date, end_date=end_date)

    def get_transactions(
        self,
        start_date: datetime.date | datetime.datetime,
        end_date: datetime.date | datetime.datetime,
    ) -> list[dict[str, Any]]:
        try:
            client = self.get_client()
            with client:
                self._handle_init_tan(client)
                account = self._get_selected_account(client)
                result = client.get_transactions(account, start_date=start_date, end_date=end_date)
                if isinstance(result, NeedTANResponse):
                    result = self._handle_tan_response(client, result)
                transactions = self._normalize_transactions(result)

            return [self._transaction_to_json(transaction, account) for transaction in transactions]
        except FinTS_Exception:
            raise
        except Exception as exc:
            raise FinTS_Exception("Could not get the transactions") from exc

    def get_account_balance(self) -> tuple[Balance, Account]:
        try:
            client = self.get_client()
            with client:
                self._handle_init_tan(client)
                account = self._get_selected_account(client)
                result = self._handle_tan_response(client, client.get_balance(account=account))
                balance_json = self.encoder.encode(result)

            return Balance.model_validate_json(balance_json), Account.from_sepa(account)
        except FinTS_Exception:
            raise
        except Exception as exc:
            raise FinTS_Exception("Could not get the balance") from exc

    def get_client(self) -> FinTS3PinTanClient:
        try:
            client = FinTS3PinTanClient(
                self.blz,
                self.user,
                self.pwd,
                self.endpoint,
                product_id=self.product_id,
            )
            minimal_interactive_cli_bootstrap(client)
            return client
        except Exception as exc:
            raise FinTS_Exception("Could not initialize the FinTS client") from exc

    def _handle_init_tan(self, client: FinTS3PinTanClient) -> None:
        while isinstance(client.init_tan_response, NeedTANResponse):
            client.init_tan_response = self._ask_for_tan(client, client.init_tan_response)

    def _get_selected_account(self, client: FinTS3PinTanClient) -> SEPAAccount:
        account = next(
            (account for account in client.get_sepa_accounts() if account.iban == self.iban),
            None,
        )
        if account is None:
            raise FinTS_Exception(f"No FinTS account found for IBAN {self.iban}.")
        return account

    def _handle_tan_response(self, client: FinTS3PinTanClient, response: Any) -> Any:
        while isinstance(response, NeedTANResponse):
            response = self._ask_for_tan(client, response)
        return response

    def _ask_for_tan(self, client: FinTS3PinTanClient, response: NeedTANResponse) -> Any:
        print("A TAN is required")
        print(response.challenge)

        if getattr(response, "challenge_hhduc", None):
            try:
                terminal_flicker_unix(response.challenge_hhduc)
            except KeyboardInterrupt:
                pass

        if response.decoupled:
            tan = input("Please press enter after confirming the transaction in your app:")
        else:
            tan = input("Please enter TAN:")

        return client.send_tan(response, tan)

    def _normalize_transactions(self, transactions: Any) -> list[Any]:
        if isinstance(transactions, tuple) and len(transactions) == 2:
            booked_streams, _pending_streams = transactions
            return self._xml_streams_to_transactions(booked_streams)

        if isinstance(transactions, list) and transactions and self._looks_like_xml(transactions[0]):
            return self._xml_streams_to_transactions(transactions)

        return transactions or []

    def _xml_streams_to_transactions(self, streams: Iterable[bytes | str | None]) -> list[FinTSTransaction]:
        transactions: list[FinTSTransaction] = []
        for stream in streams:
            if stream:
                transactions.extend(FinTSTransaction(item) for item in camt053_to_dict(stream))
        return transactions

    @staticmethod
    def _looks_like_xml(value: Any) -> bool:
        if isinstance(value, bytes):
            return value.lstrip().startswith(b"<")
        if isinstance(value, str):
            return value.lstrip().startswith("<")
        return False

    def _transaction_to_json(self, transaction: Any, account: SEPAAccount) -> dict[str, Any]:
        transaction_json = self.encoder.encode(transaction.data)
        model = Transaction.model_validate_json(transaction_json)
        data = model.model_dump(mode="json")
        data["account_iban"] = account.iban
        data["account_blz"] = account.blz
        return data
