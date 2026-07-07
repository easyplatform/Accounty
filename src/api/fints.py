from __future__ import annotations

from fastapi import HTTPException

from src.database.fin import FinTransactionStore
from src.fin.fin import FinTS_Wrapper
from src.helper.register import get_required_config_value


class FintsApiHelper:
    """Endpoint logic for FinTS transaction synchronization."""

    def update_transactions(self) -> dict:
        store = FinTransactionStore()
        account_results = []
        total_fetched = 0
        total_inserted = 0
        total_existing = 0
        total_updated = 0

        for iban in self._get_update_ibans():
            fin = FinTS_Wrapper(iban=iban)
            transactions = fin.get_10_day_transactions()
            save_result = store.save_transactions(transactions)

            total_fetched += len(transactions)
            total_inserted += save_result.inserted
            total_existing += save_result.existing
            total_updated += save_result.updated

            account_results.append(
                {
                    "iban": iban,
                    "fetched": len(transactions),
                    "inserted": save_result.inserted,
                    "existing": save_result.existing,
                    "updated": save_result.updated,
                }
            )

        return {
            "ok": True,
            "ibans": [item["iban"] for item in account_results],
            "accounts": account_results,
            "fetched": total_fetched,
            "inserted": total_inserted,
            "existing": total_existing,
            "updated": total_updated,
            "transactions": store.list_transactions(),
        }

    def update_paperless(self, database_id: int, paperless_id: int) -> dict:
        store = FinTransactionStore()
        ok = store.update_paperless_doc_id(
            database_id=database_id,
            paperless_id=paperless_id,
        )

        return {
            "ok": ok,
            "database_id": database_id,
            "paperless_id": paperless_id,
        }

    @staticmethod
    def _get_update_ibans() -> list[str]:
        configured = get_required_config_value("FIN_IBAN_CHECK")
        ibans = [iban.strip() for iban in configured.split(",") if iban.strip()]

        if not ibans:
            raise HTTPException(
                status_code=400,
                detail="Set at least one IBAN in FIN_IBAN_CHECK.",
            )

        return list(dict.fromkeys(ibans))
