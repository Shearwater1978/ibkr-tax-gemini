# tools/dedupe_transactions.py
"""Find and remove records imported twice with only letter case or spacing changed.

Preview (changes nothing):   python tools/dedupe_transactions.py
Delete the duplicates:       python tools/dedupe_transactions.py --apply

The earliest stored record of each group is kept. Back up the database
before using --apply.
"""

import argparse
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from src.db_connector import DBConnector, DBConnectorError  # noqa: E402
from src.duplicates import find_case_variant_duplicates  # noqa: E402

QUERY = (
    "SELECT rowid AS TradeId, Date, EventType, Ticker, Quantity, Price, Currency, "
    "Amount, Fee, Description, SplitRatio FROM transactions"
)


def dedupe(db, apply=False):
    """Return the duplicate rows; delete them in one transaction when apply."""
    rows = [dict(row) for row in db.conn.execute(QUERY)]
    duplicates = find_case_variant_duplicates(rows)
    if apply and duplicates:
        try:
            db.conn.execute("BEGIN")
            db.conn.executemany(
                "DELETE FROM transactions WHERE rowid = ?",
                [(row["TradeId"],) for row in duplicates],
            )
            db.conn.commit()
        except Exception:
            db.conn.rollback()
            raise
    return duplicates


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--apply", action="store_true", help="Delete the duplicates found."
    )
    args = parser.parse_args(argv)

    try:
        with DBConnector() as db:
            db.initialize_schema()
            duplicates = dedupe(db, apply=args.apply)
    except DBConnectorError as exc:
        print(f"ERROR: {exc}")
        return 1

    if not duplicates:
        print("No duplicate records found.")
        return 0
    for row in duplicates:
        print(
            f"  {row['Date']} {row['EventType']} {row['Ticker']} "
            f"{row['Quantity']} (row {row['TradeId']})"
        )
    if args.apply:
        print(f"Deleted {len(duplicates)} duplicate record(s).")
    else:
        print(
            f"Found {len(duplicates)} duplicate record(s). Nothing was changed; "
            "run again with --apply to delete them."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
