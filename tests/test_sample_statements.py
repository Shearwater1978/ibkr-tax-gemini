"""The generated sample statements: reproducible, realistic and importable."""

import csv
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "sample_statements"
sys.path.insert(0, str(ROOT / "tools"))

import generate_sample_statements as generator  # noqa: E402

# Must match the command recorded in sample_statements/README.md.
END = date(2026, 11, 30)
SEED = 2026
YEARS = (2024, 2025, 2026)


def rows(year, section):
    with open(SAMPLES / f"U12345678_{year}.csv", encoding="utf-8", newline="") as f:
        return [r for r in csv.reader(f) if r[:2] == [section, "Data"]]


def test_regeneration_equals_the_committed_files():
    files = generator.generate(END, SEED)

    assert sorted(files) == [f"U12345678_{year}.csv" for year in YEARS]
    for name, text in files.items():
        assert (SAMPLES / name).read_text(encoding="utf-8") == text, name


def test_every_isin_has_a_valid_check_digit():
    assert all(generator.isin_is_valid(i.isin) for i in generator.INSTRUMENTS)
    assert not generator.isin_is_valid("US0378331006")


def test_account_is_fictional():
    for year in YEARS:
        info = {r[2]: r[3] for r in rows(year, "Account Information")}
        assert info["Name"] == "Demo User"
        assert info["Account"] == "U12345678"


def test_portfolio_mix():
    kinds = Counter(i.kind for i in generator.INSTRUMENTS)
    currencies = {i.currency for i in generator.INSTRUMENTS}

    assert 20 <= len(generator.INSTRUMENTS) <= 30
    assert set(kinds) == {"dividend", "growth", "etf", "bond"}
    assert currencies == {"USD", "EUR"}


def test_monthly_trades_and_buy_balance():
    for year in YEARS:
        trades = rows(year, "Trades")
        per_month = Counter(r[6][:7] for r in trades)
        buys = sum(int(r[7]) > 0 for r in trades)

        assert all(10 <= n <= 12 for n in per_month.values()), per_month
        assert buys > len(trades) - buys


def test_no_sale_exceeds_the_holding():
    held = defaultdict(int)
    for year in YEARS:
        events = [(r[4], 0, r[6], int(r[7])) for r in rows(year, "Corporate Actions")]
        events += [(r[6][:10], 1, r[3], int(r[7])) for r in rows(year, "Trades")]
        for _, _, symbol, qty in sorted(events):
            held[symbol] += qty
            assert held[symbol] >= 0, symbol


def test_contains_dividends_withholding_split_and_positions():
    all_rows = {
        section: sum((rows(y, section) for y in YEARS), [])
        for section in (
            "Dividends",
            "Withholding Tax",
            "Corporate Actions",
            "Open Positions",
            "Deposits & Withdrawals",
        )
    }

    assert all(all_rows.values())
    assert any("Split 10 for 1" in r[6] for r in all_rows["Corporate Actions"])
    assert {r[2] for r in all_rows["Dividends"]} == {"USD", "EUR"}


@pytest.mark.parametrize("year", YEARS)
def test_import_and_calculate_every_year(year, monkeypatch, tmp_path):
    pytest.importorskip("sqlcipher3")
    import src.db_connector as db_connector
    from src.db_connector import DBConnector
    from src.parser import parse_csv, save_to_database
    from src.processing import process_yearly_data

    monkeypatch.setattr(db_connector, "DB_PATH", str(tmp_path / "samples.db"))
    monkeypatch.setattr("src.parser.MANUAL_FIXES_FILE", str(tmp_path / "none.csv"))
    for path in sorted(SAMPLES.glob("*.csv")):
        save_to_database(parse_csv(str(path)))

    with DBConnector() as db:
        raw = db.get_trades_for_calculation(target_year=year)
    with patch("src.processing.get_nbp_rate", return_value=Decimal("4.0")):
        sales, dividends, inventory = process_yearly_data(raw, year)

    assert sales and dividends and inventory
