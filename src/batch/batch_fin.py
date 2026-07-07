from __future__ import annotations

import datetime

from src.database.fin import FinTransactionStore
from src.fin.fin import FinTS_Wrapper
from src.helper.register import get_required_config_value, register


def main() -> None:
    register()

    fin = FinTS_Wrapper(iban=get_required_config_value("FIN_IBAN"))
    start_date = datetime.date(206, 1, 1)
    end_date = datetime.date.today()
    transactions = fin.get_transactions(start_date=start_date, end_date=end_date)

    store = FinTransactionStore()
    result = store.save_transactions(transactions)

    print(f"Date range: {start_date.isoformat()} - {end_date.isoformat()}")
    print(f"Fetched transactions: {len(transactions)}")
    print(f"Inserted: {result.inserted}")
    print(f"Existing: {result.existing}")
    print(f"Updated: {result.updated}")
    print(f"Database IDs: {result.ids}")


if __name__ == "__main__":
    main()
