# src/rate_store.py
"""NBP rates kept in the encrypted database.

Rates of completed months never change, so they are downloaded once (during
import) and read from the database afterwards. The current month is not
final and stays in memory only. The T-1 lookup itself lives in src/nbp.py and
is unchanged; this module only decides where months come from and go to.

The database is a cache for rates: if it cannot be read or written, the
calculation still runs and fetches what it needs from NBP.
"""

from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation

from src import nbp
from src.diagnostics import NBPRateError
from src.processing import needs_exchange_rate

# Currencies shown as year-end reference rates on the dashboard.
DISPLAY_CURRENCIES = ("USD", "EUR")


def year_end_rate_date(year: int) -> str:
    return min(date(year, 12, 31), date.today()).isoformat()


def _decimal(value) -> Decimal:
    try:
        return Decimal(str(value)) if value not in (None, "") else Decimal(0)
    except InvalidOperation:
        return Decimal(0)


def required_rate_dates(rows):
    """(currency, date) pairs the calculation and dashboard will look up."""
    needed = set()
    years = set()
    for row in rows:
        day = row.get("Date") or ""
        if day[:4].isdigit():
            years.add(int(day[:4]))
        currency = row.get("Currency") or ""
        if not currency or currency == "PLN":
            continue
        if needs_exchange_rate(
            row.get("EventType"),
            _decimal(row.get("Quantity")),
            _decimal(row.get("Price")),
            _decimal(row.get("Fee")),
        ):
            needed.add((currency, day))
    for year in years:
        for currency in DISPLAY_CURRENCIES:
            needed.add((currency, year_end_rate_date(year)))
    return sorted(needed)


def load_stored_rates(db_factory) -> bool:
    try:
        with db_factory() as db:
            db.initialize_schema()
            nbp.seed_month_cache(db.load_nbp_months())
        return True
    except Exception as exc:
        print(f"WARNING: stored NBP rates are unavailable ({exc}); using NBP API.")
        return False


def save_fetched_rates(db_factory) -> int:
    """Store completed months fetched from NBP; return how many were stored."""
    months = nbp.take_final_fetched_months()
    if not months:
        return 0
    try:
        with db_factory() as db:
            db.initialize_schema()
            db.save_nbp_months(months)
    except Exception as exc:
        print(f"WARNING: NBP rates could not be stored ({exc}).")
        return 0
    return len(months)


@contextmanager
def persistent_rates(db_factory):
    """Use stored rates inside the block and store newly fetched months after."""
    load_stored_rates(db_factory)
    try:
        yield
    finally:
        save_fetched_rates(db_factory)


def prefetch_rates(db_factory, rows) -> bool:
    """Download and store every rate the given transactions need.

    Stops at the first NBP failure (for example no network) so an offline
    import is not slowed down; missing rates are fetched by the calculation.
    """
    with persistent_rates(db_factory):
        try:
            for currency, day in required_rate_dates(rows):
                nbp.get_nbp_rate(currency, day)
        except NBPRateError as exc:
            print(
                f"WARNING: NBP rates were not fully downloaded ({exc}); "
                "the calculation will fetch the missing ones."
            )
            return False
    return True


def refresh_rates(db_factory) -> bool:
    """After an import: make sure the database holds the rates it needs."""
    try:
        with db_factory() as db:
            db.initialize_schema()
            rows = db.get_trades_for_calculation()
    except Exception as exc:
        print(f"WARNING: NBP rates were not refreshed ({exc}).")
        return False
    return prefetch_rates(db_factory, rows)
