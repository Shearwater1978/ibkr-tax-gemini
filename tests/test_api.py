from datetime import date
from pathlib import Path
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
import pytest

from fastapi.testclient import TestClient

from gui.backend import api
from src.diagnostics import CalculationDiagnostic, CalculationError
from src.diagnostics import ReportExportError


class FakeDatabase:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.conn = self

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False

    def initialize_schema(self):
        return None

    def execute(self, query, params=None):
        if "COUNT(*)" in query:
            return SimpleNamespace(fetchone=lambda: (len(self.rows),))
        return SimpleNamespace(fetchall=lambda: self.rows)

    def get_trades_for_calculation(self, target_year=None):
        return self.rows


def test_health_reports_ready():
    with patch.object(api, "DBConnector", return_value=FakeDatabase()):
        response = TestClient(api.app).get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "report_delivery": "open",
        "ib_integrations": True,
    }


def test_health_reports_container_settings():
    with patch.object(api, "DBConnector", return_value=FakeDatabase()), patch.object(
        api, "REPORT_DELIVERY", "download"
    ), patch.object(api, "IB_INTEGRATIONS", False):
        response = TestClient(api.app).get("/health")

    assert response.json()["report_delivery"] == "download"
    assert response.json()["ib_integrations"] is False


@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/ib/status"),
        ("post", "/ib/sync"),
        ("get", "/ib/web/status"),
        ("post", "/ib/web/sync"),
    ],
)
def test_ib_endpoints_refused_when_integrations_are_off(method, path):
    with patch.object(api, "IB_INTEGRATIONS", False), patch.object(
        api, "IBConnector"
    ) as live, patch.object(api, "IBWebConnector") as web, patch.object(
        api, "run_ib_sync_routine"
    ) as live_sync, patch.object(
        api, "run_ib_web_sync_routine"
    ) as web_sync:
        response = getattr(TestClient(api.app), method)(path)

    assert response.status_code == 403
    for connection in (live, web, live_sync, web_sync):
        connection.assert_not_called()


def test_root_serves_the_portal_page():
    response = TestClient(api.app).get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "IBKR Tax Architect" in response.text


def test_years_are_sorted_newest_first():
    database = FakeDatabase([("2022",), ("2025",), ("2024",), ("2025",)])
    with patch.object(api, "DBConnector", return_value=database):
        response = TestClient(api.app).get("/years")

    assert response.status_code == 200
    assert response.json() == {"years": [2025, 2024, 2022]}


def test_import_reports_inserted_and_skipped_counts():
    database = FakeDatabase([("2025-01-01",)])
    with patch.object(
        api, "run_import_routine", return_value={"inserted": 2, "skipped": 1}
    ), patch.object(api, "DBConnector", return_value=database):
        response = TestClient(api.app).post("/import")

    assert response.status_code == 200
    assert response.json()["inserted"] == 2
    assert response.json()["skipped"] == 1
    assert response.json()["count"] == 1


def test_import_reports_identity_resolution_counts():
    database = FakeDatabase([("2025-01-01",)])
    result = {
        "inserted": 1,
        "skipped": 0,
        "identity_resolved": 3,
        "identity_unresolved": 2,
    }
    with patch.object(api, "run_import_routine", return_value=result), patch.object(
        api, "DBConnector", return_value=database
    ):
        response = TestClient(api.app).post("/import")

    assert response.status_code == 200
    assert response.json()["identity_resolved"] == 3
    assert response.json()["identity_unresolved"] == 2


def test_missing_year_data_preserves_404():
    with patch.object(api, "DBConnector", return_value=FakeDatabase()):
        response = TestClient(api.app).get("/calculate/2025")

    assert response.status_code == 404
    assert response.json()["detail"] == "No data found"


def test_ib_status_not_configured_by_default_without_mocking_connector():
    """No .env / IB_LIVE_ENABLED set: the real IBConnector must refuse to
    connect immediately (no socket attempt), so this must return fast and
    report configured=False without needing a live IB Gateway."""
    with patch.object(api, "IB_LIVE_ENABLED", False), patch(
        "src.ib_connector.IB_LIVE_ENABLED", False
    ):
        response = TestClient(api.app).get("/ib/status")

    assert response.status_code == 200
    data = response.json()
    assert data["configured"] is False
    assert data["connected"] is False
    assert "not enabled" in data["error"]


def test_ib_status_reports_connected_when_gateway_reachable():
    with patch.object(api, "IBConnector") as mock_connector_cls:
        mock_ib = mock_connector_cls.return_value.__enter__.return_value
        mock_ib.health_check.return_value = None
        response = TestClient(api.app).get("/ib/status")

    assert response.status_code == 200
    data = response.json()
    assert data["connected"] is True
    assert data["error"] is None
    assert data["port"] == api.IB_PORT


def test_ib_status_reports_error_without_raising_when_gateway_unreachable():
    with patch.object(api, "IBConnector") as mock_connector_cls:
        mock_connector_cls.return_value.__enter__.side_effect = api.IBConnectionError(
            "Could not connect to IB Gateway/TWS at 127.0.0.1:4002"
        )
        response = TestClient(api.app).get("/ib/status")

    assert response.status_code == 200
    data = response.json()
    assert data["connected"] is False
    assert "Could not connect" in data["error"]


def test_ib_status_does_not_block_csv_import_flow():
    database = FakeDatabase([("2025-01-01",)])
    with patch.object(api, "IBConnector") as mock_connector_cls, patch.object(
        api, "run_import_routine", return_value={"inserted": 1, "skipped": 0}
    ), patch.object(api, "DBConnector", return_value=database):
        mock_connector_cls.return_value.__enter__.side_effect = api.IBConnectionError(
            "Gateway unreachable"
        )
        client = TestClient(api.app)

        ib_response = client.get("/ib/status")
        import_response = client.post("/import")

    assert ib_response.status_code == 200
    assert ib_response.json()["connected"] is False
    assert import_response.status_code == 200
    assert import_response.json()["inserted"] == 1


def test_ib_sync_reports_success():
    with patch.object(
        api,
        "run_ib_sync_routine",
        return_value={
            "status": "success",
            "message": "IB live sync finished",
            "inserted": 3,
            "skipped": 1,
        },
    ):
        response = TestClient(api.app).post("/ib/sync")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["inserted"] == 3
    assert data["skipped"] == 1


def test_ib_sync_reports_failure_without_raising():
    with patch.object(
        api,
        "run_ib_sync_routine",
        return_value={
            "status": "error",
            "message": "Could not connect to IB Gateway/TWS",
            "inserted": 0,
            "skipped": 0,
        },
    ):
        response = TestClient(api.app).post("/ib/sync")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "error"
    assert "Could not connect" in data["message"]


def test_ib_sync_unexpected_exception_is_reported_not_raised():
    with patch.object(api, "run_ib_sync_routine", side_effect=RuntimeError("boom")):
        response = TestClient(api.app).post("/ib/sync")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "error"
    assert "boom" in data["message"]


def test_ib_web_status_reports_login_required_without_raising():
    with patch.object(api, "IBWebConnector") as mock_connector_cls:
        mock_connector_cls.return_value.__enter__.side_effect = api.IBWebConnectionError(
            "Client Portal Gateway session is not authenticated. Log in via the browser."
        )
        response = TestClient(api.app).get("/ib/web/status")

    assert response.status_code == 200
    data = response.json()
    assert data["connected"] is False
    assert "Log in via the browser" in data["error"]


def test_ib_web_status_reports_connected():
    with patch.object(api, "IBWebConnector") as mock_connector_cls:
        mock_ib = mock_connector_cls.return_value.__enter__.return_value
        mock_ib.health_check.return_value = None
        response = TestClient(api.app).get("/ib/web/status")

    assert response.status_code == 200
    assert response.json()["connected"] is True


def test_ib_web_sync_reports_success():
    with patch.object(
        api,
        "run_ib_web_sync_routine",
        return_value={
            "status": "success",
            "message": "IB Web API sync finished",
            "inserted": 3,
            "skipped": 1,
        },
    ):
        response = TestClient(api.app).post("/ib/web/sync")

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_ib_web_sync_reports_failure_without_raising():
    with patch.object(
        api,
        "run_ib_web_sync_routine",
        return_value={
            "status": "error",
            "message": "Log in via the browser at https://localhost:5000",
            "inserted": 0,
            "skipped": 0,
        },
    ):
        response = TestClient(api.app).post("/ib/web/sync")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "error"
    assert "Log in via the browser" in data["message"]


def test_ib_web_status_does_not_depend_on_tws_configuration():
    with patch.object(api, "IB_LIVE_ENABLED", False), patch.object(
        api, "IB_WEB_API_ENABLED", True
    ), patch.object(api, "IBWebConnector") as mock_web_connector_cls:
        mock_ib = mock_web_connector_cls.return_value.__enter__.return_value
        mock_ib.health_check.return_value = None
        response = TestClient(api.app).get("/ib/web/status")

    data = response.json()
    assert data["configured"] is True
    assert data["connected"] is True


def test_ib_status_does_not_depend_on_web_api_configuration():
    with patch.object(api, "IB_LIVE_ENABLED", True), patch.object(
        api, "IB_WEB_API_ENABLED", False
    ), patch.object(api, "IBConnector") as mock_connector_cls:
        mock_ib = mock_connector_cls.return_value.__enter__.return_value
        mock_ib.health_check.return_value = None
        response = TestClient(api.app).get("/ib/status")

    data = response.json()
    assert data["configured"] is True
    assert data["connected"] is True


def test_ib_web_status_does_not_block_csv_import_flow():
    database = FakeDatabase([("2025-01-01",)])
    with patch.object(api, "IBWebConnector") as mock_web_connector_cls, patch.object(
        api, "run_import_routine", return_value={"inserted": 1, "skipped": 0}
    ), patch.object(api, "DBConnector", return_value=database):
        mock_web_connector_cls.return_value.__enter__.side_effect = (
            api.IBWebConnectionError("CPGW unavailable")
        )
        client = TestClient(api.app)

        web_response = client.get("/ib/web/status")
        import_response = client.post("/import")

    assert web_response.status_code == 200
    assert web_response.json()["connected"] is False
    assert import_response.status_code == 200
    assert import_response.json()["inserted"] == 1


def test_calculation_diagnostic_is_structured():
    diagnostic = CalculationDiagnostic(
        code="NBP_RATE_MISSING",
        message="No NBP rate found.",
        currency="USD",
        date="2025-01-02",
    )
    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api, "process_yearly_data", side_effect=CalculationError(diagnostic)
    ):
        response = TestClient(api.app).get("/calculate/2025")

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "NBP_RATE_MISSING"
    assert response.json()["detail"]["currency"] == "USD"


def test_calculation_returns_by_ticker_summary_with_existing_fields():
    gains = [
        {"ticker": "MSFT", "profit_loss": 100.5},
        {"ticker": "MSFT", "profit_loss": -20.0},
    ]
    dividends = [
        {
            "ex_date": "2025-03-01",
            "ticker": "KO",
            "gross_amount_pln": 30.0,
            "tax_withheld_pln": 0.0,
            "currency": "USD",
            "rate": 4.0,
        },
        {
            "ex_date": "2025-04-01",
            "ticker": "MSFT",
            "gross_amount_pln": 5.0,
            "tax_withheld_pln": 0.0,
            "currency": "USD",
            "rate": 4.0,
        },
    ]
    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api, "process_yearly_data", return_value=(gains, dividends, [], [])
    ), patch.object(
        api, "collect_all_trade_data", return_value=({}, {})
    ), patch.object(
        api, "export_to_excel", side_effect=ReportExportError("write failed")
    ), patch.object(
        api, "generate_pdf", None
    ):
        response = TestClient(api.app).get("/calculate/2025")

    data = response.json()
    assert response.status_code == 200
    assert data["by_ticker"] == [
        {"ticker": "KO", "profit": 0.0, "dividends": 30.0, "sales": 0},
        {"ticker": "MSFT", "profit": 80.5, "dividends": 5.0, "sales": 2},
    ]
    assert data["summary"] == {
        "pln_profit": 80.5,
        "pln_dividend_gross": 35.0,
        "open_positions_count": 0,
    }
    assert {"status", "complete", "errors", "pdf_available", "excel_available"} <= set(
        data
    )


def test_calculation_returns_dividend_payment_details():
    dividends = [
        {
            "ex_date": "2025-03-01",
            "ticker": "KO",
            "gross_amount_pln": 30.0,
            "tax_withheld_pln": 4.5,
            "currency": "USD",
            "rate": 4.0,
        }
    ]
    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api, "process_yearly_data", return_value=([], dividends, [], [])
    ), patch.object(
        api, "collect_all_trade_data", return_value=({}, {})
    ), patch.object(
        api, "export_to_excel", side_effect=ReportExportError("write failed")
    ), patch.object(
        api, "generate_pdf", None
    ):
        data = TestClient(api.app).get("/calculate/2025").json()

    assert data["dividends"] == [
        {
            "ex_date": "2025-03-01",
            "ticker": "KO",
            "currency": "USD",
            "rate": 4.0,
            "gross_pln": 30.0,
            "tax_withheld_pln": 4.5,
        }
    ]
    assert data["summary"]["pln_dividend_gross"] == 30.0
    assert {"status", "complete", "errors", "pdf_available", "excel_available"} <= set(
        data
    )


def test_calculation_returns_empty_dividends_list_without_dividends():
    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api, "process_yearly_data", return_value=([], [], [], [])
    ), patch.object(
        api, "collect_all_trade_data", return_value=({}, {})
    ), patch.object(
        api, "export_to_excel", side_effect=ReportExportError("write failed")
    ), patch.object(
        api, "generate_pdf", None
    ):
        data = TestClient(api.app).get("/calculate/2025").json()

    assert data["dividends"] == []
    assert data["inventory"] == []


def test_calculation_returns_open_lot_details():
    inventory = [
        {
            "ticker": "KO",
            "buy_date": "2024-02-01",
            "quantity": 2.5,
            "cost_per_share": 60.0,
            "total_cost": 600.0,
            "currency": "USD",
            "isin": "US1912161007",
        },
        {
            "ticker": "KO",
            "buy_date": "2024-03-01",
            "quantity": 1.0,
            "cost_per_share": 62.0,
            "total_cost": 250.0,
            "currency": "USD",
        },
    ]
    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api, "process_yearly_data", return_value=([], [], inventory, [])
    ), patch.object(
        api, "collect_all_trade_data", return_value=({}, {})
    ), patch.object(
        api, "export_to_excel", side_effect=ReportExportError("write failed")
    ), patch.object(
        api, "generate_pdf", None
    ):
        data = TestClient(api.app).get("/calculate/2025").json()

    assert data["inventory"][0] == {
        "ticker": "KO",
        "buy_date": "2024-02-01",
        "quantity": 2.5,
        "cost_per_share": 60.0,
        "total_cost": 600.0,
        "currency": "USD",
    }
    assert len(data["inventory"]) == data["summary"]["open_positions_count"] == 2
    assert {"status", "complete", "errors", "dividends", "by_ticker"} <= set(data)


def test_calculation_reports_export_availability_without_writing_files(tmp_path):
    database = FakeDatabase([{"TradeId": 1}])
    with patch.object(api, "DBConnector", return_value=database), patch.object(
        api, "process_yearly_data", return_value=([], [], [], [])
    ), patch.object(api, "export_to_excel") as excel, patch.object(
        api, "generate_pdf", None
    ), patch.object(
        api, "project_root", tmp_path
    ):
        response = TestClient(api.app).get("/calculate/2025")

    assert response.status_code == 200
    assert response.json()["complete"] is True
    assert response.json()["excel_available"] is True
    assert response.json()["pdf_available"] is False
    excel.assert_not_called()
    assert not (tmp_path / "output").exists()


def test_open_generates_report_then_opens_it(tmp_path, no_system_viewer):
    def write_excel(sheets, path, meta, summary):
        Path(path).write_bytes(b"xlsx")

    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api, "process_yearly_data", return_value=([], [], [], [])
    ), patch.object(
        api, "collect_all_trade_data", return_value=({}, {})
    ), patch.object(
        api, "export_to_excel", side_effect=write_excel
    ), patch.object(
        api, "project_root", tmp_path
    ), patch.object(
        api.platform, "system", return_value="Darwin"
    ):
        response = TestClient(api.app).get("/open/excel/2025")

    report = tmp_path / "output" / "tax_report_2025.xlsx"
    assert response.status_code == 200
    assert report.is_file()
    no_system_viewer.assert_called_once_with(("open", str(report)))


def test_open_reports_export_failure_and_opens_nothing(tmp_path, no_system_viewer):
    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api, "process_yearly_data", return_value=([], [], [], [])
    ), patch.object(
        api, "collect_all_trade_data", return_value=({}, {})
    ), patch.object(
        api, "export_to_excel", side_effect=ReportExportError("write failed")
    ), patch.object(
        api, "project_root", tmp_path
    ):
        response = TestClient(api.app).get("/open/excel/2025")

    assert response.status_code == 500
    assert response.json()["detail"] == "write failed"
    no_system_viewer.assert_not_called()


def test_open_pdf_without_generator_is_unavailable(no_system_viewer):
    with patch.object(api, "generate_pdf", None):
        response = TestClient(api.app).get("/open/pdf/2025")

    assert response.status_code == 503
    no_system_viewer.assert_not_called()


def test_calculation_returns_identity_change_diagnostic_without_failing():
    diagnostic = CalculationDiagnostic(
        code="IDENTITY_CHANGE",
        message="Ticker OKE changed identity.",
        ticker="OKE",
        date="2025-03-04",
        previous_isin="US6826801036",
        new_isin="NEW-ISIN",
    )
    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api,
        "process_yearly_data",
        return_value=([], [], [], [diagnostic]),
    ), patch.object(
        api, "collect_all_trade_data", return_value=({}, {})
    ), patch.object(
        api, "export_to_excel"
    ), patch.object(
        api, "generate_pdf", None
    ):
        response = TestClient(api.app).get("/calculate/2025")

    assert response.status_code == 200
    assert response.json()["diagnostics"] == [
        {
            "code": "IDENTITY_CHANGE",
            "message": "Ticker OKE changed identity.",
            "ticker": "OKE",
            "date": "2025-03-04",
            "currency": None,
            "quantity": None,
            "isin": None,
            "previous_isin": "US6826801036",
            "new_isin": "NEW-ISIN",
        }
    ]


def test_calculation_omits_identity_diagnostics_when_no_change_exists():
    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api, "process_yearly_data", return_value=([], [], [], [])
    ), patch.object(
        api, "collect_all_trade_data", return_value=({}, {})
    ), patch.object(
        api, "export_to_excel"
    ), patch.object(
        api, "generate_pdf", None
    ):
        response = TestClient(api.app).get("/calculate/2025")

    assert response.status_code == 200
    assert "diagnostics" not in response.json()


@pytest.fixture(autouse=True)
def no_system_viewer():
    # Opening a report must never launch a real application from tests.
    with patch.object(api.subprocess, "call") as call, patch.object(
        api.os, "startfile", create=True
    ):
        yield call


def test_missing_report_returns_404():
    with patch.object(api, "DBConnector", return_value=FakeDatabase([])):
        response = TestClient(api.app).get("/open/excel/2099")
    assert response.status_code == 404
    assert response.json()["detail"] == "No data found"


def test_coverage_returns_one_result_per_planned_sale():
    database = FakeDatabase(
        [
            {
                "TradeId": 1,
                "Date": "2024-01-01",
                "EventType": "BUY",
                "Ticker": "AAPL",
                "Quantity": 5,
                "Currency": "PLN",
            }
        ]
    )
    with patch.object(api, "DBConnector", return_value=database):
        response = TestClient(api.app).post(
            "/coverage",
            json={
                "planned_sales": [
                    {"ticker": "AAPL", "quantity": 2, "as_of": "2024-02-01"},
                    {"ticker": "MSFT", "quantity": 1, "as_of": "2024-02-01"},
                ]
            },
        )

    assert response.status_code == 200
    assert [item["ticker"] for item in response.json()["results"]] == ["AAPL", "MSFT"]
    assert response.json()["results"][0]["status"] == "COVERED"
    assert response.json()["results"][1]["status"] == "NOT_COVERED"


def test_coverage_rejects_invalid_planned_sale():
    response = TestClient(api.app).post(
        "/coverage",
        json={
            "planned_sales": [{"ticker": "AAPL", "quantity": 0, "as_of": "2024-02-01"}]
        },
    )

    assert response.status_code == 422


@pytest.fixture(autouse=True)
def fake_nbp_rates():
    rates = {"USD": Decimal("4.00"), "EUR": Decimal("4.40")}
    with patch.object(api, "get_nbp_rate", side_effect=lambda c, d: rates[c]):
        yield


def _calculate(gains=(), year=2024):
    with patch.object(
        api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])
    ), patch.object(
        api, "process_yearly_data", return_value=(list(gains), [], [], [])
    ), patch.object(
        api, "collect_all_trade_data", return_value=({}, {})
    ), patch.object(
        api, "export_to_excel", side_effect=ReportExportError("write failed")
    ), patch.object(
        api, "generate_pdf", None
    ):
        return TestClient(api.app).get(f"/calculate/{year}").json()


def test_calculation_returns_year_end_fx_rates():
    data = _calculate(year=2024)
    assert data["fx"] == {"date": "2024-12-31", "rates": {"USD": 4.0, "EUR": 4.4}}


def test_calculation_caps_fx_date_at_today_for_current_year():
    data = _calculate(year=date.today().year)
    assert data["fx"]["date"] == date.today().isoformat()


def test_calculation_omits_currency_without_rate():
    def rate(currency, day):
        if currency == "EUR":
            raise RuntimeError("no rate")
        return Decimal("4.00")

    with patch.object(api, "get_nbp_rate", side_effect=rate):
        data = _calculate()
    assert data["fx"]["rates"] == {"USD": 4.0}


def test_calculation_returns_sales_matching_ticker_profit():
    gains = [
        {
            "ticker": "KO",
            "sale_date": "2024-05-01",
            "quantity": 2.0,
            "sale_price": 60.0,
            "currency": "USD",
            "sale_amount": 480.0,
            "cost_basis": 400.0,
            "profit_loss": 80.0,
        },
        {"ticker": "KO", "profit_loss": -10.0},
    ]
    data = _calculate(gains)
    assert data["sales"][0] == {
        "ticker": "KO",
        "sale_date": "2024-05-01",
        "quantity": 2.0,
        "sale_price": 60.0,
        "currency": "USD",
        "sale_amount_pln": 480.0,
        "cost_basis_pln": 400.0,
        "profit_loss_pln": 80.0,
    }
    assert (
        sum(s["profit_loss_pln"] for s in data["sales"])
        == data["by_ticker"][0]["profit"]
    )


def test_calculation_returns_empty_sales_without_sales():
    assert _calculate()["sales"] == []


@pytest.fixture
def clean_price_cache():
    api._price_cache.clear()
    yield
    api._price_cache.clear()


def _yahoo_response(status, price=None, currency="USD"):
    body = {
        "chart": {
            "result": [{"meta": {"regularMarketPrice": price, "currency": currency}}]
        }
    }
    return SimpleNamespace(status_code=status, json=lambda: body)


def test_prices_returns_quotes_and_omits_unknown_symbols(clean_price_cache):
    def fake_get(url, **kwargs):
        if "AAPL" in url:
            return _yahoo_response(200, 333.69)
        return _yahoo_response(404)

    with patch.object(api.requests, "get", side_effect=fake_get):
        data = TestClient(api.app).get("/prices?tickers=aapl,NOPE,AAPL").json()
    assert data["prices"] == {"AAPL": {"price": 333.69, "currency": "USD"}}


def test_prices_survives_provider_failure(clean_price_cache):
    with patch.object(api.requests, "get", side_effect=RuntimeError("offline")):
        response = TestClient(api.app).get("/prices?tickers=AAPL")
    assert response.status_code == 200
    assert response.json()["prices"] == {}


def test_prices_rejects_invalid_input():
    client = TestClient(api.app)
    assert client.get("/prices?tickers=").status_code == 422
    assert client.get("/prices?tickers=../x").status_code == 422


def test_coverage_calculation_error_returns_422_with_hint():
    removal = "OLD(XX1) Merged(Acquisition) WITH XX2 59 {} 500 (OLD, CORP, XX1)"
    rows = [
        {
            "TradeId": trade_id,
            "Date": date_value,
            "EventType": event_type,
            "Ticker": "OLD",
            "Quantity": quantity,
            "Price": 0.0,
            "Currency": "PLN",
            "Amount": 0.0,
            "Fee": 0.0,
            "Description": description,
            "SplitRatio": None,
        }
        for trade_id, date_value, event_type, quantity, description in (
            (1, "2021-11-10", "BUY", 15.0, "IBKR Trade"),
            (2, "2022-04-01", "MERGER", -15.0, removal.format("FOR")),
            (3, "2022-04-01", "MERGER", -15.0, removal.format("for")),
        )
    ]
    with patch.object(api, "DBConnector", return_value=FakeDatabase(rows)):
        response = TestClient(api.app).post(
            "/coverage",
            json={
                "planned_sales": [
                    {"ticker": "OLD", "quantity": 1, "as_of": "2024-12-31"}
                ]
            },
        )

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["code"] == "UNMATCHED_SELL"
    assert detail["ticker"] == "OLD"
    assert any("dedupe_transactions.py --apply" in line for line in detail["hint"])


def _patched_export(tmp_path):
    def write_excel(sheets, path, meta, summary):
        Path(path).write_bytes(b"xlsx")

    return (
        patch.object(api, "DBConnector", return_value=FakeDatabase([{"TradeId": 1}])),
        patch.object(api, "process_yearly_data", return_value=([], [], [], [])),
        patch.object(api, "collect_all_trade_data", return_value=({}, {})),
        patch.object(api, "export_to_excel", side_effect=write_excel),
        patch.object(api, "project_root", tmp_path),
    )


def test_download_generates_report_and_returns_it(tmp_path, no_system_viewer):
    p1, p2, p3, p4, p5 = _patched_export(tmp_path)
    with p1, p2, p3, p4, p5:
        response = TestClient(api.app).get("/download/excel/2025")

    assert response.status_code == 200
    assert response.content == b"xlsx"
    assert "spreadsheetml" in response.headers["content-type"]
    assert 'filename="tax_report_2025.xlsx"' in response.headers["content-disposition"]
    no_system_viewer.assert_not_called()


def test_download_rejects_unknown_report_type():
    response = TestClient(api.app).get("/download/csv/2025")

    assert response.status_code == 404


def test_download_reports_export_failure(tmp_path):
    p1, p2, p3, _, p5 = _patched_export(tmp_path)
    failing = patch.object(
        api, "export_to_excel", side_effect=ReportExportError("write failed")
    )
    with p1, p2, p3, failing, p5:
        response = TestClient(api.app).get("/download/excel/2025")

    assert response.status_code == 500
    assert response.json()["detail"] == "write failed"


def test_open_is_refused_in_download_mode(tmp_path, no_system_viewer):
    p1, p2, p3, p4, p5 = _patched_export(tmp_path)
    with p1, p2, p3, p4, p5, patch.object(api, "REPORT_DELIVERY", "download"):
        response = TestClient(api.app).get("/open/excel/2025")

    assert response.status_code == 409
    no_system_viewer.assert_not_called()
    assert not (tmp_path / "output").exists()
