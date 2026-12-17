from decimal import Decimal
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src import year_results
from src.db_connector import DBConnector
from src.diagnostics import CalculationDiagnostic, CalculationError, NBPRateError
from src.parser import save_to_database
from src.processing import process_yearly_data

pytest.importorskip("sqlcipher3")


@pytest.fixture(autouse=True)
def no_manual_fixes(monkeypatch, tmp_path):
    monkeypatch.setattr("src.parser.MANUAL_FIXES_FILE", str(tmp_path / "none.csv"))


def trade(day, qty, price="100", ticker="AAPL"):
    return {
        "date": day,
        "type": "BUY" if Decimal(qty) > 0 else "SELL",
        "ticker": ticker,
        "qty": Decimal(qty),
        "price": Decimal(price),
        "currency": "PLN",
        "commission": Decimal("-1"),
        "source": f"IBKR Trade {day} {qty}",
    }


def import_trades(*trades):
    save_to_database(
        {"trades": list(trades), "dividends": [], "taxes": [], "corp_actions": []}
    )


class CountingProcess:
    def __init__(self):
        self.calls = []

    def __call__(self, rows, year, include_diagnostics=False):
        self.calls.append(year)
        return process_yearly_data(rows, year, include_diagnostics=include_diagnostics)


def test_fingerprint_ignores_row_order_and_follows_data_and_version(monkeypatch):
    rows = [{"TradeId": 2, "Quantity": 1.0}, {"TradeId": 1, "Quantity": 5.0}]
    key = year_results.fingerprint(rows)

    assert year_results.fingerprint(list(reversed(rows))) == key
    assert year_results.fingerprint([{**rows[0], "Quantity": 2.0}, rows[1]]) != key
    monkeypatch.setattr(year_results, "CALCULATION_VERSION", "next")
    assert year_results.fingerprint(rows) != key


def test_stored_result_is_reused_and_equals_a_fresh_calculation():
    import_trades(trade("2023-02-01", "10"), trade("2023-06-01", "-4", "120"))
    process = CountingProcess()

    first = year_results.result_for_year(DBConnector, 2023, process)
    second = year_results.result_for_year(DBConnector, 2023, process)

    assert process.calls == [2023]
    assert second == first
    with DBConnector() as db:
        fresh = year_results.build_year_payload(
            db.get_trades_for_calculation(2023), 2023
        )
    assert second == fresh
    assert first["summary"]["open_positions_count"] == 1


def test_later_year_keeps_earlier_result_but_earlier_change_invalidates():
    import_trades(trade("2023-02-01", "10"))
    process = CountingProcess()
    year_results.result_for_year(DBConnector, 2023, process)

    import_trades(trade("2024-03-01", "5"))
    year_results.result_for_year(DBConnector, 2023, process)
    assert process.calls == [2023]

    import_trades(trade("2023-01-15", "2"))
    result = year_results.result_for_year(DBConnector, 2023, process)
    assert process.calls == [2023, 2023]
    assert result["summary"]["open_positions_count"] == 2


def test_blocking_diagnostic_is_stored():
    import_trades(trade("2023-02-01", "1"), trade("2023-06-01", "-5"))
    process = CountingProcess()

    for _ in range(2):
        with pytest.raises(CalculationError) as error:
            year_results.result_for_year(DBConnector, 2023, process)
        assert error.value.diagnostic.code == "UNMATCHED_SELL"
    assert process.calls == [2023]


def test_nbp_errors_are_not_stored():
    import_trades(trade("2023-02-01", "10"))
    failure = NBPRateError(CalculationDiagnostic(code="NBP_NETWORK_ERROR", message="x"))

    def offline(rows, year, include_diagnostics=False):
        raise failure

    with pytest.raises(NBPRateError):
        year_results.result_for_year(DBConnector, 2023, offline)

    process = CountingProcess()
    year_results.result_for_year(DBConnector, 2023, process)
    assert process.calls == [2023]


def test_unreadable_store_still_returns_a_result(capsys):
    import_trades(trade("2023-02-01", "10"))

    class NoStore(DBConnector):
        def load_year_result(self, year):
            raise RuntimeError("corrupt")

    result = year_results.result_for_year(NoStore, 2023)

    assert result["summary"]["open_positions_count"] == 1
    assert "stored results are unavailable" in capsys.readouterr().out


def test_year_without_transactions_returns_none():
    assert year_results.result_for_year(DBConnector, 2023) is None


def test_refresh_after_import_stores_every_year_and_reports_blocked_ones():
    import_trades(
        trade("2022-02-01", "10"),
        trade("2023-02-01", "1", ticker="MSFT"),
        trade("2023-06-01", "-5", ticker="MSFT"),
        trade("2024-02-01", "3"),
    )

    summary = year_results.refresh_after_import(DBConnector)

    assert summary == {
        "years": [2022, 2023, 2024],
        "blocked": [2023, 2024],
        "failed": [],
    }
    with DBConnector() as db:
        assert all(db.load_year_result(year) for year in (2022, 2023, 2024))


def test_api_serves_stored_result_without_recalculating():
    from gui.backend import api

    import_trades(trade("2023-02-01", "10"), trade("2023-06-01", "-4", "120"))
    year_results.refresh_after_import(DBConnector)

    with patch.object(api, "process_yearly_data") as process, patch.object(
        api, "get_nbp_rate", return_value=Decimal("4")
    ):
        response = TestClient(api.app).get("/calculate/2023")

    assert response.status_code == 200
    process.assert_not_called()
    assert response.json()["summary"]["open_positions_count"] == 1
    assert len(response.json()["sales"]) == 1


def test_api_returns_stored_diagnostic_as_422():
    from gui.backend import api

    import_trades(trade("2023-02-01", "1"), trade("2023-06-01", "-5"))
    year_results.refresh_after_import(DBConnector)

    with patch.object(api, "process_yearly_data") as process:
        response = TestClient(api.app).get("/calculate/2023")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "UNMATCHED_SELL"
    process.assert_not_called()
