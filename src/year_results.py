# src/year_results.py
"""Per-year calculation results kept in the encrypted database.

Every import calculates each year once and stores the result together with a
fingerprint of the transactions that year's calculation reads (everything up
to 31 December) and of CALCULATION_VERSION. A stored result is used only while
that fingerprint matches, so it always equals a fresh calculation.

The database is a cache here: if it cannot be read or written, the year is
calculated as before.
"""

import hashlib
import json
from dataclasses import asdict

from src.diagnostics import CalculationDiagnostic, CalculationError, NBPRateError
from src.processing import process_yearly_data
from src.rate_store import persistent_rates

# Increase when a code change can alter results for unchanged transactions.
CALCULATION_VERSION = "1"


def fingerprint(rows) -> str:
    ordered = sorted((dict(row) for row in rows), key=lambda r: r.get("TradeId") or 0)
    canonical = json.dumps(
        [CALCULATION_VERSION, ordered], sort_keys=True, default=str, ensure_ascii=True
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_year_payload(raw_trades, year, process=process_yearly_data) -> dict:
    """Calculation part of the dashboard response for one year."""
    realized_gains, dividends, inventory, diagnostics = process(
        raw_trades, year, include_diagnostics=True
    )
    by_ticker = {}
    for r in realized_gains:
        row = by_ticker.setdefault(
            r["ticker"],
            {"ticker": r["ticker"], "profit": 0.0, "dividends": 0.0, "sales": 0},
        )
        row["profit"] += r["profit_loss"]
        row["sales"] += 1
    for d in dividends:
        row = by_ticker.setdefault(
            d["ticker"],
            {"ticker": d["ticker"], "profit": 0.0, "dividends": 0.0, "sales": 0},
        )
        row["dividends"] += d["gross_amount_pln"]

    payload = {
        "by_ticker": sorted(by_ticker.values(), key=lambda x: x["ticker"]),
        "dividends": [
            {
                "ex_date": d["ex_date"],
                "ticker": d["ticker"],
                "currency": d["currency"],
                "rate": d["rate"],
                "gross_pln": d["gross_amount_pln"],
                "tax_withheld_pln": d["tax_withheld_pln"],
            }
            for d in dividends
        ],
        "sales": [
            {
                "ticker": r["ticker"],
                "sale_date": r.get("sale_date"),
                "quantity": r.get("quantity"),
                "sale_price": r.get("sale_price"),
                "currency": r.get("currency"),
                "sale_amount_pln": r.get("sale_amount"),
                "cost_basis_pln": r.get("cost_basis"),
                "profit_loss_pln": r["profit_loss"],
            }
            for r in realized_gains
        ],
        "inventory": [
            {
                "ticker": lot["ticker"],
                "buy_date": lot["buy_date"],
                "quantity": lot["quantity"],
                "cost_per_share": lot["cost_per_share"],
                "total_cost": lot["total_cost"],
                "currency": lot["currency"],
            }
            for lot in inventory
        ],
        "summary": {
            "pln_profit": sum(r["profit_loss"] for r in realized_gains),
            "pln_dividend_gross": sum(d["gross_amount_pln"] for d in dividends),
            "open_positions_count": len(inventory),
        },
    }
    if diagnostics:
        payload["diagnostics"] = [asdict(diagnostic) for diagnostic in diagnostics]
    # Same JSON round trip as a stored result, so both are identical.
    return json.loads(json.dumps(payload, default=_json_value))


def _json_value(value):
    # Decimal and similar numbers become floats, as in the API response.
    try:
        return float(value)
    except (TypeError, ValueError):
        return str(value)


def _decode(entry: dict) -> dict:
    if "error" in entry:
        raise CalculationError(CalculationDiagnostic(**entry["error"]))
    return entry["result"]


def _load(db, year):
    try:
        return db.load_year_result(year)
    except Exception as exc:
        print(f"WARNING: stored results are unavailable ({exc}); calculating.")
        return None


def _save(db_factory, year, key, entry):
    try:
        with db_factory() as db:
            db.initialize_schema()
            db.save_year_result(year, key, json.dumps(entry))
    except Exception as exc:
        print(f"WARNING: result for {year} could not be stored ({exc}).")


def result_for_year(db_factory, year, process=process_yearly_data):
    """Stored result of the year if valid, otherwise calculate and store it.

    Returns None when the year has no transactions. A blocking diagnostic is
    raised as CalculationError, stored or fresh. NBP errors are temporary
    (network) and are never stored.
    """
    with db_factory() as db:
        db.initialize_schema()
        rows = db.get_trades_for_calculation(target_year=year)
        stored = _load(db, year) if rows else None
    if not rows:
        return None
    key = fingerprint(rows)
    if stored and stored[0] == key:
        return _decode(json.loads(stored[1]))

    try:
        with persistent_rates(db_factory):
            entry = {"result": build_year_payload(rows, year, process)}
    except NBPRateError:
        raise
    except CalculationError as exc:
        entry = {"error": asdict(exc.diagnostic)}
    _save(db_factory, year, key, entry)
    return _decode(entry)


def precompute_years(db_factory, process=process_yearly_data) -> dict:
    """Calculate and store every year with transactions; never raises."""
    try:
        with db_factory() as db:
            db.initialize_schema()
            years = db.get_transaction_years()
    except Exception as exc:
        print(f"WARNING: results were not precalculated ({exc}).")
        return {"years": [], "blocked": [], "failed": []}

    blocked, failed = [], []
    for year in years:
        try:
            result_for_year(db_factory, year, process)
        except NBPRateError as exc:
            failed.append(year)
            print(f"WARNING: {year} was not precalculated: {exc}")
        except CalculationError as exc:
            blocked.append(year)
            print(f"WARNING: {year} stored with [{exc.diagnostic.code}]: {exc}")
        except Exception as exc:
            failed.append(year)
            print(f"WARNING: {year} was not precalculated ({exc}).")
    if years:
        print(f"Stored results for {len(years) - len(failed)} of {len(years)} year(s).")
    return {"years": years, "blocked": blocked, "failed": failed}


def refresh_after_import(db_factory) -> dict:
    """Store the NBP rates and the results of every year after an import."""
    from src.rate_store import refresh_rates

    refresh_rates(db_factory)
    return precompute_years(db_factory)
