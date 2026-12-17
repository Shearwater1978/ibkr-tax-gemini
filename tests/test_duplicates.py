import importlib.util
from pathlib import Path

import pytest

from src.db_connector import DBConnector
from src.diagnostics import CalculationDiagnostic
from src.duplicates import (
    CLEANUP_COMMAND,
    find_case_variant_duplicates,
    unmatched_inventory_hint,
)

REMOVAL = (
    "OLD(XX0000000001) Merged(Acquisition) WITH XX0000000002 59 {word} 500 "
    "(OLD, OLD CORP, XX0000000001)"
)


def db_row(trade_id, description, event_type="MERGER", quantity=-15.0):
    return {
        "TradeId": trade_id,
        "Date": "2022-04-01",
        "EventType": event_type,
        "Ticker": "OLD",
        "Quantity": quantity,
        "Price": 0.0,
        "Currency": "USD",
        "Amount": 0.0,
        "Fee": 0.0,
        "Description": description,
        "SplitRatio": None,
    }


def unmatched(ticker="OLD"):
    return CalculationDiagnostic(
        code="UNMATCHED_SELL",
        message="Sell exceeds available inventory",
        ticker=ticker,
        date="2022-04-01",
        quantity=15.0,
    )


def test_case_variant_keeps_earliest_row():
    rows = [
        db_row(7, REMOVAL.format(word="for")),
        db_row(3, REMOVAL.format(word="FOR")),
    ]

    duplicates = find_case_variant_duplicates(rows)

    assert [row["TradeId"] for row in duplicates] == [7]


def test_whitespace_variant_is_a_duplicate():
    rows = [
        db_row(1, REMOVAL.format(word="FOR")),
        db_row(2, REMOVAL.format(word="FOR").replace(" WITH ", "  WITH ")),
    ]

    assert [row["TradeId"] for row in find_case_variant_duplicates(rows)] == [2]


@pytest.mark.parametrize(
    "other",
    [
        db_row(2, REMOVAL.format(word="TO")),  # different words
        db_row(2, REMOVAL.format(word="FOR")),  # identical text: SourceKey decides
        db_row(2, REMOVAL.format(word="for"), quantity=-14.0),  # different quantity
        db_row(2, "dividend", event_type="DIVIDEND"),  # income rows are excluded
    ],
)
def test_distinct_rows_are_not_duplicates(other):
    rows = [db_row(1, REMOVAL.format(word="FOR")), other]

    assert find_case_variant_duplicates(rows) == []


def test_hint_names_cleanup_command_when_duplicates_exist():
    rows = [
        db_row(1, REMOVAL.format(word="FOR")),
        db_row(2, REMOVAL.format(word="for")),
    ]

    hint = "\n".join(unmatched_inventory_hint(rows, unmatched()))

    assert "1 duplicate record(s)" in hint
    assert "(1 for OLD)" in hint
    assert f"{CLEANUP_COMMAND}\n" in hint
    assert f"{CLEANUP_COMMAND} --apply" in hint


def test_hint_points_to_missing_history_without_duplicates():
    hint = unmatched_inventory_hint(
        [db_row(1, REMOVAL.format(word="FOR"))], unmatched()
    )

    assert len(hint) == 1
    assert "acquisitions of OLD before 2022-04-01" in hint[0]


def test_no_hint_for_other_diagnostics():
    diagnostic = CalculationDiagnostic(code="NBP_RATE_MISSING", message="no rate")

    assert unmatched_inventory_hint([], diagnostic) == []


@pytest.fixture
def encrypted_database(monkeypatch, tmp_path):
    pytest.importorskip("sqlcipher3")
    import src.db_connector as db_connector

    database_path = str(tmp_path / "transactions.db")
    monkeypatch.setattr(db_connector, "DB_PATH", database_path)
    monkeypatch.setattr(db_connector, "DB_KEY", "test-key")
    with DBConnector() as db:
        db.initialize_schema()
        for key, word in (("key-upper", "FOR"), ("key-lower", "for")):
            db.conn.execute(
                "INSERT INTO transactions (Date, EventType, Ticker, Quantity, Price, "
                "Currency, Amount, Fee, Description, SourceKey) "
                "VALUES ('2022-04-01', 'MERGER', 'OLD', -15, 0, 'USD', 0, 0, ?, ?)",
                (REMOVAL.format(word=word), key),
            )
        db.conn.commit()
    return database_path


def load_tool():
    path = Path(__file__).resolve().parents[1] / "tools" / "dedupe_transactions.py"
    spec = importlib.util.spec_from_file_location("dedupe_transactions", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stored_descriptions():
    with DBConnector() as db:
        return [row["Description"] for row in db.get_trades_for_calculation()]


def test_tool_preview_changes_nothing(encrypted_database, capsys):
    assert load_tool().main([]) == 0

    assert "Found 1 duplicate record(s). Nothing was changed" in capsys.readouterr().out
    assert len(stored_descriptions()) == 2


def test_tool_apply_deletes_later_variant(encrypted_database, capsys):
    tool = load_tool()

    assert tool.main(["--apply"]) == 0
    assert "Deleted 1 duplicate record(s)." in capsys.readouterr().out
    assert stored_descriptions() == [REMOVAL.format(word="FOR")]

    assert tool.main([]) == 0
    assert "No duplicate records found." in capsys.readouterr().out
