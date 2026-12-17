import re
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from src import nbp, rate_store
from src.db_connector import DBConnector
from src.diagnostics import NBPRateError
from src.processing import process_yearly_data


@pytest.fixture(autouse=True)
def empty_rate_cache(monkeypatch):
    monkeypatch.setattr(nbp, "_MONTHLY_CACHE", {})
    monkeypatch.setattr(nbp, "_FETCHED_MONTHS", set())


class FakeNBP:
    """Answers NBP range requests with a rate on every weekday."""

    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def get(self, url, timeout=None):
        self.calls.append(url)
        if self.fail:
            raise ConnectionError("offline")
        currency, start, end = re.search(
            r"/a/(\w+)/(\d{4}-\d{2}-\d{2})/(\d{4}-\d{2}-\d{2})/", url
        ).groups()
        day, last = date.fromisoformat(start), date.fromisoformat(end)
        rates = []
        while day <= last:
            if day.weekday() < 5:
                mid = f"{4 if currency == 'USD' else 5}.{day.month:02d}{day.day:02d}"
                rates.append({"effectiveDate": day.isoformat(), "mid": float(mid)})
            day += timedelta(days=1)
        return SimpleNamespace(status_code=200, json=lambda: {"rates": rates})


@pytest.fixture
def fake_nbp(monkeypatch):
    fake = FakeNBP()
    monkeypatch.setattr(nbp.requests, "get", fake.get)
    return fake


@pytest.fixture
def encrypted_database(monkeypatch, tmp_path):
    pytest.importorskip("sqlcipher3")
    import src.db_connector as db_connector

    monkeypatch.setattr(db_connector, "DB_PATH", str(tmp_path / "rates.db"))
    monkeypatch.setattr(db_connector, "DB_KEY", "test-key")
    monkeypatch.setattr("src.parser.MANUAL_FIXES_FILE", str(tmp_path / "none.csv"))
    return DBConnector


def trade(trade_id, day, event_type="BUY", currency="USD", quantity=10, price=100):
    return {
        "TradeId": trade_id,
        "Date": day,
        "EventType": event_type,
        "Ticker": "AAPL",
        "Quantity": quantity,
        "Price": price,
        "Currency": currency,
        "Amount": 0,
        "Fee": -1,
        "Description": "IBKR Trade",
        "SplitRatio": None,
        "ISIN": "",
    }


def history():
    return [
        trade(1, "2023-03-15"),
        trade(2, "2023-06-20", event_type="SELL", quantity=-4, price=120),
        {**trade(3, "2023-05-18", event_type="DIVIDEND", quantity=0), "Amount": 3},
    ]


def test_required_rate_dates_follow_the_calculation():
    rows = history() + [
        trade(4, "2023-07-01", currency="PLN"),
        trade(5, "2023-07-03", event_type="MERGER", quantity=-1, price=0),
        trade(6, "2023-07-04", event_type="TRANSFER", quantity=2, price=50),
        trade(7, "2023-07-05", event_type="TRANSFER", quantity=2, price=0),
    ]
    for row in rows[-2:]:
        row["Fee"] = 0

    assert rate_store.required_rate_dates(rows) == [
        ("EUR", "2023-12-31"),
        ("USD", "2023-03-15"),
        ("USD", "2023-05-18"),
        ("USD", "2023-06-20"),
        ("USD", "2023-07-04"),
        ("USD", "2023-12-31"),
    ]


def test_months_round_trip_exactly(encrypted_database):
    months = {("USD", 2023, 3): {"2023-03-14": Decimal("4.3912")}, ("EUR", 2023, 4): {}}
    with encrypted_database() as db:
        db.initialize_schema()
        db.save_nbp_months(months)
        assert db.load_nbp_months() == {
            ("USD", 2023, 3): {"2023-03-14": "4.3912"},
            ("EUR", 2023, 4): {},
        }


def test_rates_are_downloaded_once_and_read_from_the_database(
    encrypted_database, fake_nbp, monkeypatch
):
    assert rate_store.prefetch_rates(encrypted_database, history())
    downloaded = len(fake_nbp.calls)
    assert downloaded > 0

    # New process: empty memory, no network.
    monkeypatch.setattr(nbp, "_MONTHLY_CACHE", {})
    offline = FakeNBP(fail=True)
    monkeypatch.setattr(nbp.requests, "get", offline.get)

    with rate_store.persistent_rates(encrypted_database):
        assert nbp.get_nbp_rate("USD", "2023-03-15") == Decimal("4.0314")
        gains, dividends, _ = process_yearly_data(history(), 2023)

    assert offline.calls == []
    assert gains and dividends


def test_stored_rates_give_the_same_result_as_nbp(encrypted_database, fake_nbp):
    with rate_store.persistent_rates(encrypted_database):
        online = process_yearly_data(history(), 2023)

    nbp._MONTHLY_CACHE.clear()
    with rate_store.persistent_rates(encrypted_database):
        stored = process_yearly_data(history(), 2023)

    assert stored == online


def test_current_month_is_not_stored(encrypted_database, fake_nbp):
    today = date.today()
    rows = [trade(1, today.isoformat())]

    rate_store.prefetch_rates(encrypted_database, rows)

    with encrypted_database() as db:
        stored = db.load_nbp_months()
    assert (rows[0]["Currency"], today.year, today.month) not in stored


def test_prefetch_stops_at_first_network_failure(
    encrypted_database, monkeypatch, capsys
):
    offline = FakeNBP(fail=True)
    monkeypatch.setattr(nbp.requests, "get", offline.get)

    assert rate_store.prefetch_rates(encrypted_database, history()) is False
    assert len(offline.calls) == 1
    assert "not fully downloaded" in capsys.readouterr().out


def test_unreadable_store_falls_back_to_nbp(fake_nbp, capsys):
    class BrokenDatabase:
        def __enter__(self):
            raise RuntimeError("locked")

        def __exit__(self, *args):
            return False

    with rate_store.persistent_rates(BrokenDatabase):
        assert nbp.get_nbp_rate("USD", "2023-03-15") == Decimal("4.0314")

    out = capsys.readouterr().out
    assert "stored NBP rates are unavailable" in out
    assert "could not be stored" in out


def test_import_refresh_stores_rates_for_imported_trades(encrypted_database, fake_nbp):
    from src.parser import save_to_database

    save_to_database(
        {
            "trades": [
                {
                    "date": "2023-03-15",
                    "type": "BUY",
                    "ticker": "AAPL",
                    "qty": Decimal("10"),
                    "price": Decimal("100"),
                    "currency": "USD",
                    "commission": Decimal("-1"),
                    "source": "IBKR Trade",
                }
            ],
            "dividends": [],
            "taxes": [],
            "corp_actions": [],
        }
    )

    assert rate_store.refresh_rates(encrypted_database)

    with encrypted_database() as db:
        stored = db.load_nbp_months()
    assert stored[("USD", 2023, 3)]["2023-03-14"] == "4.0314"
    assert ("EUR", 2023, 12) in stored


def test_nbp_error_is_not_swallowed_by_calculation(monkeypatch):
    offline = FakeNBP(fail=True)
    monkeypatch.setattr(nbp.requests, "get", offline.get)

    with pytest.raises(NBPRateError):
        process_yearly_data(history(), 2023)
