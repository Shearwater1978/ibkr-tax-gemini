import json
import sys
from unittest.mock import patch

import pytest

import main

REMOVAL = "OLD(XX1) Merged(Acquisition) WITH XX2 59 {word} 500 (OLD, CORP, XX1)"


def db_row(trade_id, event_type, date, ticker, quantity, description=""):
    return {
        "TradeId": trade_id,
        "Date": date,
        "EventType": event_type,
        "Ticker": ticker,
        "Quantity": quantity,
        "Price": 10.0 if event_type == "BUY" else 0.0,
        "Currency": "PLN",
        "Amount": 0.0,
        "Fee": 0.0,
        "Description": description,
        "SplitRatio": None,
        "ISIN": "",
    }


def history(duplicate=True):
    rows = [
        db_row(1, "BUY", "2021-11-10", "OLD", 15.0, "IBKR Trade"),
        db_row(2, "MERGER", "2022-04-01", "OLD", -15.0, REMOVAL.format(word="FOR")),
        db_row(5, "BUY", "2024-01-01", "AAPL", 10.0, "IBKR Trade"),
    ]
    if duplicate:
        rows.append(
            db_row(4, "MERGER", "2022-04-01", "OLD", -15.0, REMOVAL.format(word="for"))
        )
    return rows


class FakeDatabase:
    def __init__(self, rows):
        self.rows = rows

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def initialize_schema(self):
        return None

    def get_trades_for_calculation(self, target_year=None, ticker=None):
        return self.rows


def run_main(monkeypatch, rows, *argv):
    monkeypatch.setattr(sys, "argv", ["main.py", *argv])
    with patch.object(main, "DBConnector", return_value=FakeDatabase(rows)):
        with pytest.raises(SystemExit) as exit_info:
            main.main()
    return exit_info.value.code


def test_calculation_error_names_cleanup_command(monkeypatch, capsys):
    code = run_main(monkeypatch, history(), "--target-year", "2022")

    out = capsys.readouterr().out
    assert code == 1
    assert "CRITICAL ERROR [UNMATCHED_SELL]" in out
    assert "python tools/dedupe_transactions.py --apply" in out
    assert "Traceback" not in out


def test_calculation_error_without_duplicates_points_to_history(monkeypatch, capsys):
    rows = history(duplicate=False)
    rows[0]["Quantity"] = 5.0

    code = run_main(monkeypatch, rows, "--target-year", "2022")

    out = capsys.readouterr().out
    assert code == 1
    assert "No duplicate records found" in out
    assert "acquisitions of OLD before 2022-04-01" in out


def test_coverage_of_unrelated_ticker_succeeds(monkeypatch, capsys):
    monkeypatch.setattr(
        sys, "argv", ["main.py", "--planned-sale", "AAPL:10:2024-12-31"]
    )
    with patch.object(main, "DBConnector", return_value=FakeDatabase(history())):
        main.main()

    assert "AAPL: COVERED" in capsys.readouterr().out


def test_coverage_calculation_error_has_no_traceback(monkeypatch, capsys):
    code = run_main(
        monkeypatch,
        history(),
        "--planned-sale",
        "OLD:1:2024-12-31",
        "--coverage-output",
        "json",
    )

    out = capsys.readouterr().out
    assert code == 2
    assert "COVERAGE ERROR [UNMATCHED_SELL]" in out
    assert "python tools/dedupe_transactions.py" in out


def test_coverage_file_with_unexpected_key(monkeypatch, capsys, tmp_path):
    planned = tmp_path / "planned-sales.json"
    planned.write_text(
        json.dumps(
            [{"ticker": "AAPL", "quantity": 1, "as_of": "2024-12-31", "note": "x"}]
        ),
        encoding="utf-8",
    )

    code = run_main(monkeypatch, history(), "--coverage-file", str(planned))

    assert code == 2
    assert "unexpected key(s): note" in capsys.readouterr().out


def test_coverage_file_and_arguments_are_combined(monkeypatch, capsys, tmp_path):
    planned = tmp_path / "planned-sales.json"
    planned.write_text(
        json.dumps([{"ticker": "AAPL", "quantity": "2.5", "as_of": "2024-12-31"}]),
        encoding="utf-8",
    )
    rows = history(duplicate=False) + [
        db_row(6, "BUY", "2024-02-01", "MSFT", 3.0, "IBKR Trade")
    ]
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "--coverage-file",
            str(planned),
            "--planned-sale",
            "MSFT:3:2024-12-31",
            "--coverage-output",
            "json",
        ],
    )
    with patch.object(main, "DBConnector", return_value=FakeDatabase(rows)):
        main.main()

    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "COVERED"
    assert [result["ticker"] for result in report["results"]] == ["AAPL", "MSFT"]


def test_malformed_planned_sale_argument(monkeypatch, capsys):
    code = run_main(monkeypatch, history(), "--planned-sale", "AAPL:10")

    assert code == 2
    assert "must look like TICKER:QUANTITY:YYYY-MM-DD" in capsys.readouterr().out
