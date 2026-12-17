import os
import platform
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from datetime import date
from decimal import Decimal
from typing import List

import requests
import uvicorn
from decouple import config
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

current_dir = Path(__file__).resolve().parent
project_root = current_dir.parents[1]
sys.path.insert(0, str(project_root))

from main import (
    prepare_data_for_pdf,
    run_import_routine,
    run_ib_sync_routine,
    run_ib_web_sync_routine,
)
from src.broker_nav import find_broker_nav
from src.data_collector import collect_all_trade_data
from src.db_connector import DBConnector
from src.diagnostics import CalculationError, ReportExportError
from src.excel_exporter import export_to_excel
from src.processing import process_yearly_data
from src.nbp import get_nbp_rate
from src.rate_store import DISPLAY_CURRENCIES, persistent_rates, year_end_rate_date
from src.fifo_coverage import PlannedSale, check_coverage
from src.year_results import result_for_year
from src.duplicates import unmatched_inventory_hint
from src.ib_connector import (
    IBConnector,
    IBConnectionError,
    IB_HOST,
    IB_PORT,
    IB_CLIENT_ID,
    IB_LIVE_ENABLED,
)
from src.ib_web_connector import (
    IBWebConnector,
    IBWebConnectionError,
    IB_WEB_API_ENABLED,
    IB_WEB_BASE_URL,
)

try:
    from src.report_pdf import generate_pdf
except ImportError:
    generate_pdf = None

# Run settings; the defaults keep the local and desktop behavior. The
# container image listens on all interfaces, downloads reports through the
# browser and switches the IB integrations off.
API_HOST = config("API_HOST", default="127.0.0.1")
REPORT_DELIVERY = config("REPORT_DELIVERY", default="open")
IB_INTEGRATIONS = config("IB_INTEGRATIONS", default=True, cast=bool)
if REPORT_DELIVERY not in ("open", "download"):
    raise ValueError("REPORT_DELIVERY must be 'open' or 'download'")

REPORT_MEDIA_TYPES = {
    "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf",
}


class YearResponse(BaseModel):
    years: List[int]


class ImportResponse(BaseModel):
    status: str
    message: str
    count: int
    inserted: int
    skipped: int
    identity_resolved: int = 0
    identity_unresolved: int = 0


class PlannedSaleRequest(BaseModel):
    ticker: str
    quantity: Decimal
    as_of: date


class CoverageRequest(BaseModel):
    planned_sales: List[PlannedSaleRequest]


class IBStatusResponse(BaseModel):
    configured: bool
    host: str
    port: int
    client_id: int
    connected: bool
    error: str | None = None


class IBTradeSummary(BaseModel):
    ticker: str
    date: str
    type: str
    qty: str
    price: str
    currency: str


class IBSyncResponse(BaseModel):
    status: str
    message: str
    inserted: int
    skipped: int
    trades: List[IBTradeSummary] = []


class IBWebStatusResponse(BaseModel):
    configured: bool
    base_url: str
    connected: bool
    error: str | None = None


app = FastAPI(title="IBKR Tax Calculator API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["null", "http://localhost", "http://127.0.0.1"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def get_file_paths(year: int):
    if year < 1900 or year > 2200:
        raise HTTPException(status_code=422, detail="Invalid report year")
    output_dir = project_root / "output"
    return output_dir / f"tax_report_{year}.xlsx", output_dir / f"tax_report_{year}.pdf"


def open_file_system(filepath: Path):
    if not filepath.is_file():
        raise HTTPException(status_code=404, detail="Report file not found")
    try:
        if platform.system() == "Darwin":
            subprocess.call(("open", str(filepath)))
        elif platform.system() == "Windows":
            os.startfile(str(filepath))
        else:
            subprocess.call(("xdg-open", str(filepath)))
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail="Could not open report file"
        ) from exc


@app.get("/", include_in_schema=False)
def portal_page():
    return FileResponse(current_dir.parent / "ui" / "index.html")


@app.get("/health")
def health_check():
    try:
        with DBConnector() as db:
            db.initialize_schema()
        return {
            "status": "ready",
            "report_delivery": REPORT_DELIVERY,
            "ib_integrations": IB_INTEGRATIONS,
        }
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Backend is not ready") from exc


def require_ib_integrations():
    """Refuse IB endpoints, before any connection, when they are switched off."""
    if not IB_INTEGRATIONS:
        raise HTTPException(
            status_code=403, detail="IB integrations are disabled in this installation"
        )


@app.get("/ib/status", response_model=IBStatusResponse)
def ib_status():
    """Report IB Gateway/TWS configuration and connectivity.

    This is a diagnostic, best-effort check: it never raises, so a
    missing/unreachable Gateway cannot block the CSV import workflow.
    """
    require_ib_integrations()
    base = {
        "configured": IB_LIVE_ENABLED,
        "host": IB_HOST,
        "port": IB_PORT,
        "client_id": IB_CLIENT_ID,
    }
    try:
        with IBConnector(timeout=3) as ib:
            ib.health_check()
        return {**base, "connected": True, "error": None}
    except IBConnectionError as exc:
        return {**base, "connected": False, "error": str(exc)}
    except Exception as exc:
        return {**base, "connected": False, "error": f"Unexpected error: {exc}"}


@app.post("/ib/sync", response_model=IBSyncResponse)
def ib_sync():
    """Manually trigger a read-only IB Gateway/TWS live sync.

    Reports success or failure consistently in the response body (status
    200 either way) instead of raising, since a Gateway connection issue
    is an expected, actionable condition rather than a server bug. This
    never touches the CSV import workflow.
    """
    require_ib_integrations()
    try:
        result = run_ib_sync_routine()
        return result
    except Exception as exc:
        import traceback

        print(f"IB sync error: {exc}")
        traceback.print_exc()
        return {
            "status": "error",
            "message": f"IB live sync failed unexpectedly: {exc}",
            "inserted": 0,
            "skipped": 0,
        }


@app.get("/ib/web/status", response_model=IBWebStatusResponse)
def ib_web_status():
    require_ib_integrations()
    base = {"configured": IB_WEB_API_ENABLED, "base_url": IB_WEB_BASE_URL}
    try:
        with IBWebConnector(timeout=3) as ib:
            ib.health_check()
        return {**base, "connected": True, "error": None}
    except IBWebConnectionError as exc:
        return {**base, "connected": False, "error": str(exc)}
    except Exception as exc:
        return {**base, "connected": False, "error": f"Unexpected error: {exc}"}


@app.post("/ib/web/sync", response_model=IBSyncResponse)
def ib_web_sync():
    require_ib_integrations()
    try:
        return run_ib_web_sync_routine()
    except Exception as exc:
        print(f"IB Web API sync error: {exc}")
        return {
            "status": "error",
            "message": f"IB Web API sync failed unexpectedly: {exc}",
            "inserted": 0,
            "skipped": 0,
        }


@app.get("/years", response_model=YearResponse)
def get_available_years():
    try:
        with DBConnector() as db:
            rows = db.conn.execute(
                "SELECT DISTINCT SUBSTR(Date, 1, 4) FROM transactions "
                "WHERE Date IS NOT NULL"
            ).fetchall()
        years = sorted(
            {int(row[0]) for row in rows if row[0] and str(row[0]).isdigit()},
            reverse=True,
        )
        return {"years": years}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc


@app.post("/import", response_model=ImportResponse)
def run_import():
    try:
        result = run_import_routine()
        with DBConnector() as db:
            count_row = db.conn.execute("SELECT COUNT(*) FROM transactions").fetchone()
            count = count_row[0] if count_row else 0
        return {
            "status": "success",
            "message": "Import finished",
            "count": count,
            "inserted": result.get("inserted", 0),
            "skipped": result.get("skipped", 0),
            "identity_resolved": result.get("identity_resolved", 0),
            "identity_unresolved": result.get("identity_unresolved", 0),
        }
    except Exception as exc:
        import traceback

        print(f"Import error: {exc}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Import failed") from exc


@app.post("/coverage")
def coverage_check(request: CoverageRequest):
    if not request.planned_sales:
        raise HTTPException(
            status_code=422, detail="At least one planned sale is required"
        )
    try:
        planned_sales = [
            PlannedSale(item.ticker, item.quantity, item.as_of.isoformat())
            for item in request.planned_sales
        ]
        with DBConnector() as db:
            raw_trades = db.get_trades_for_calculation()
        return check_coverage(raw_trades, planned_sales)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except CalculationError as exc:
        detail = asdict(exc.diagnostic)
        detail["hint"] = unmatched_inventory_hint(raw_trades, exc.diagnostic)
        raise HTTPException(status_code=422, detail=detail) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc


def get_fx_rates(year: int) -> dict:
    rate_date = year_end_rate_date(year)
    rates = {}
    for currency in DISPLAY_CURRENCIES:
        try:
            rates[currency] = float(get_nbp_rate(currency, rate_date))
        except Exception:
            continue
    return {"date": rate_date, "rates": rates}


YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
PRICE_CACHE_SECONDS = 300
MAX_PRICE_TICKERS = 200
_price_cache: dict = {}


def fetch_yahoo_price(symbol: str):
    cached = _price_cache.get(symbol)
    if cached and time.time() - cached[0] < PRICE_CACHE_SECONDS:
        return cached[1]
    result = None
    try:
        response = requests.get(
            YAHOO_CHART_URL.format(symbol=symbol),
            params={"interval": "1d", "range": "1d"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=8,
        )
        if response.status_code == 200:
            meta = response.json()["chart"]["result"][0]["meta"]
            price = float(meta["regularMarketPrice"])
            if price > 0:
                result = {"price": price, "currency": meta["currency"]}
    except Exception:
        result = None
    _price_cache[symbol] = (time.time(), result)
    return result


@app.get("/prices")
def get_prices(tickers: str):
    symbols = []
    for raw in tickers.split(","):
        symbol = raw.strip().upper()
        if re.fullmatch(r"[A-Z0-9.\-]{1,12}", symbol) and symbol not in symbols:
            symbols.append(symbol)
    if not symbols or len(symbols) > MAX_PRICE_TICKERS:
        raise HTTPException(status_code=422, detail="Provide 1-200 valid tickers")
    with ThreadPoolExecutor(max_workers=8) as pool:
        quotes = list(pool.map(fetch_yahoo_price, symbols))
    return {
        "source": "Yahoo Finance",
        "prices": {s: q for s, q in zip(symbols, quotes) if q},
    }


def _diagnostic_error(exc: CalculationError) -> HTTPException:
    diagnostic = exc.diagnostic
    return HTTPException(
        status_code=422,
        detail={
            "code": diagnostic.code,
            "message": diagnostic.message,
            "ticker": diagnostic.ticker,
            "date": diagnostic.date,
            "currency": diagnostic.currency,
            "quantity": diagnostic.quantity,
            "isin": diagnostic.isin,
            "previous_isin": diagnostic.previous_isin,
            "new_isin": diagnostic.new_isin,
        },
    )


@app.get("/calculate/{year}")
def calculate_report(year: int):
    get_file_paths(year)  # rejects implausible years with 422
    try:
        # Stored result while the data is unchanged; files are made on open.
        payload = result_for_year(DBConnector, year, process=process_yearly_data)
        if payload is None:
            raise HTTPException(status_code=404, detail="No data found")
        with persistent_rates(DBConnector):
            fx = get_fx_rates(year)
        response = {
            "status": "success",
            "by_ticker": payload["by_ticker"],
            "dividends": payload["dividends"],
            "sales": payload["sales"],
            "fx": fx,
            "complete": True,
            "inventory": payload["inventory"],
            "broker_nav": find_broker_nav(project_root / "data", year),
            "errors": [],
            "pdf_available": generate_pdf is not None,
            "excel_available": True,
            "summary": payload["summary"],
        }
        if payload.get("diagnostics"):
            response["diagnostics"] = payload["diagnostics"]
        return response
    except HTTPException:
        raise
    except CalculationError as exc:
        raise _diagnostic_error(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Calculation failed") from exc


def export_report(kind: str, year: int) -> Path:
    """Write the Excel or PDF report of a year from the current data."""
    excel_path, pdf_path = get_file_paths(year)
    if kind == "pdf" and generate_pdf is None:
        raise HTTPException(status_code=503, detail="PDF generator is unavailable")
    try:
        with DBConnector() as db:
            raw_trades = db.get_trades_for_calculation(target_year=year)
        if not raw_trades:
            raise HTTPException(status_code=404, detail="No data found")
        with persistent_rates(DBConnector):
            realized_gains, dividends, inventory, diagnostics = process_yearly_data(
                raw_trades, year, include_diagnostics=True
            )
        excel_path.parent.mkdir(parents=True, exist_ok=True)
        if kind == "excel":
            sheets, ticker_summary = collect_all_trade_data(
                realized_gains, dividends, inventory, diagnostics
            )
            export_to_excel(sheets, str(excel_path), {"Year": year}, ticker_summary)
            path = excel_path
        else:
            pdf_data = prepare_data_for_pdf(
                year, raw_trades, realized_gains, dividends, inventory, diagnostics
            )
            generate_pdf(pdf_data, str(pdf_path))
            path = pdf_path
    except HTTPException:
        raise
    except CalculationError as exc:
        raise _diagnostic_error(exc) from exc
    except ReportExportError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"{kind.upper()} export failed"
        ) from exc
    if not path.is_file():
        raise HTTPException(status_code=500, detail=f"{kind.upper()} export failed")
    return path


def open_report(kind: str, year: int):
    if REPORT_DELIVERY == "download":
        raise HTTPException(
            status_code=409, detail="Reports are downloaded in this installation"
        )
    open_file_system(export_report(kind, year))
    return {"status": "success"}


@app.get("/open/excel/{year}")
def open_excel(year: int):
    return open_report("excel", year)


@app.get("/open/pdf/{year}")
def open_pdf(year: int):
    return open_report("pdf", year)


@app.get("/download/{kind}/{year}")
def download_report(kind: str, year: int):
    if kind not in REPORT_MEDIA_TYPES:
        raise HTTPException(status_code=404, detail="Unknown report type")
    path = export_report(kind, year)
    return FileResponse(path, media_type=REPORT_MEDIA_TYPES[kind], filename=path.name)


if __name__ == "__main__":
    uvicorn.run(app, host=API_HOST, port=8000)
