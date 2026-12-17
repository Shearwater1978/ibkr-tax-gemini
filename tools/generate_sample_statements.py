"""Generate fictional IBKR Activity Statements for trying the project.

Nothing here is derived from real statements: the account holder and number
are fictional, prices follow an invented random walk, and quantities are
random. Only the instruments themselves (symbols, names, ISINs) are real
public securities, so the files look like a real portfolio.

The output is deterministic for a given seed and end date and uses only
basic arithmetic, so it is identical on every platform. No network access.

    python tools/generate_sample_statements.py --end 2026-11-30 --seed 2026

writes one file per year (the end date's year and the two years before it)
to sample_statements/.
"""

import argparse
import csv
import io
import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ACCOUNT = "U12345678"
HOLDER = "Demo User"
EURUSD = Decimal("1.08")  # Fixed rate, only for the USD net asset value.
CENT = Decimal("0.01")
SQRT_252 = 15.874507866387544
MONTH_NAMES = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
QUARTERS = {
    "jan": (1, 4, 7, 10),
    "feb": (2, 5, 8, 11),
    "mar": (3, 6, 9, 12),
}
MONTHLY = tuple(range(1, 13))


@dataclass(frozen=True)
class Instrument:
    symbol: str
    name: str
    isin: str
    exchange: str
    currency: str
    kind: str  # dividend, growth, etf, bond
    price: float  # starting price (invented)
    drift: float  # yearly drift of the random walk
    vol: float  # yearly volatility of the random walk
    dps: str  # dividend per share and payment, "0" for none
    months: tuple  # payment months
    withholding: str  # withholding tax rate on dividends


# fmt: off
INSTRUMENTS = [
    # Dividend stocks
    Instrument("KO", "COCA-COLA CO/THE", "US1912161007", "NYSE", "USD", "dividend", 60, 0.05, 0.15, "0.485", (4, 7, 10, 12), "0.15"),
    Instrument("PEP", "PEPSICO INC", "US7134481081", "NASDAQ", "USD", "dividend", 168, 0.02, 0.16, "1.355", (1, 3, 6, 9), "0.15"),
    Instrument("JNJ", "JOHNSON & JOHNSON", "US4781601046", "NYSE", "USD", "dividend", 157, 0.03, 0.15, "1.24", QUARTERS["mar"], "0.15"),
    Instrument("PG", "PROCTER & GAMBLE CO/THE", "US7427181091", "NYSE", "USD", "dividend", 147, 0.05, 0.14, "1.0065", QUARTERS["feb"], "0.15"),
    Instrument("O", "REALTY INCOME CORP", "US7561091049", "NYSE", "USD", "dividend", 57, 0.02, 0.18, "0.264", MONTHLY, "0.15"),
    Instrument("MO", "ALTRIA GROUP INC", "US02209S1033", "NYSE", "USD", "dividend", 41, 0.08, 0.17, "1.02", QUARTERS["jan"], "0.15"),
    Instrument("VZ", "VERIZON COMMUNICATIONS INC", "US92343V1044", "NYSE", "USD", "dividend", 38, 0.06, 0.18, "0.6775", QUARTERS["feb"], "0.15"),
    Instrument("XOM", "EXXON MOBIL CORP", "US30231G1022", "NYSE", "USD", "dividend", 100, 0.04, 0.22, "0.99", QUARTERS["mar"], "0.15"),
    Instrument("ABBV", "ABBVIE INC", "US00287Y1091", "NYSE", "USD", "dividend", 155, 0.1, 0.2, "1.64", QUARTERS["feb"], "0.15"),
    # Growth stocks
    Instrument("AAPL", "APPLE INC", "US0378331005", "NASDAQ", "USD", "growth", 185, 0.12, 0.25, "0.25", QUARTERS["feb"], "0.15"),
    Instrument("MSFT", "MICROSOFT CORP", "US5949181045", "NASDAQ", "USD", "growth", 375, 0.14, 0.24, "0.83", QUARTERS["mar"], "0.15"),
    Instrument("NVDA", "NVIDIA CORP", "US67066G1040", "NASDAQ", "USD", "growth", 480, 0.45, 0.5, "0.04", QUARTERS["mar"], "0.15"),
    Instrument("AMZN", "AMAZON.COM INC", "US0231351067", "NASDAQ", "USD", "growth", 150, 0.18, 0.32, "0", (), "0.15"),
    Instrument("GOOGL", "ALPHABET INC-CL A", "US02079K3059", "NASDAQ", "USD", "growth", 140, 0.16, 0.3, "0", (), "0.15"),
    Instrument("META", "META PLATFORMS INC-CLASS A", "US30303M1027", "NASDAQ", "USD", "growth", 350, 0.2, 0.38, "0.525", QUARTERS["mar"], "0.15"),
    Instrument("TSLA", "TESLA INC", "US88160R1014", "NASDAQ", "USD", "growth", 245, 0.1, 0.6, "0", (), "0.15"),
    Instrument("AMD", "ADVANCED MICRO DEVICES", "US0079031078", "NASDAQ", "USD", "growth", 140, 0.08, 0.5, "0", (), "0.15"),
    # Equity ETFs
    Instrument("VOO", "VANGUARD S&P 500 ETF", "US9229083632", "ARCA", "USD", "etf", 435, 0.12, 0.17, "1.74", QUARTERS["mar"], "0.15"),
    Instrument("SCHD", "SCHWAB US DIVIDEND EQUITY ETF", "US8085247976", "ARCA", "USD", "etf", 76, 0.06, 0.15, "0.66", QUARTERS["mar"], "0.15"),
    Instrument("QQQ", "INVESCO QQQ TRUST SERIES 1", "US46090E1038", "NASDAQ", "USD", "etf", 410, 0.15, 0.22, "0.72", QUARTERS["mar"], "0.15"),
    Instrument("VWRL", "VANGUARD FTSE ALL-WORLD UCITS", "IE00B3RBWM25", "AEB", "EUR", "etf", 105, 0.1, 0.15, "0.58", QUARTERS["mar"], "0"),
    # Bond ETFs
    Instrument("BND", "VANGUARD TOTAL BOND MARKET", "US9219378356", "NASDAQ", "USD", "bond", 72, 0.01, 0.06, "0.225", MONTHLY, "0.15"),
    Instrument("TLT", "ISHARES 20+ YEAR TREASURY BD", "US4642874329", "NASDAQ", "USD", "bond", 98, -0.01, 0.14, "0.33", MONTHLY, "0.15"),
    Instrument("IEF", "ISHARES 7-10 YEAR TREASURY BD", "US4642874402", "NASDAQ", "USD", "bond", 95, 0.01, 0.07, "0.28", MONTHLY, "0.15"),
    Instrument("IEGA", "ISHARES CORE EUR GOVT BOND", "IE00B4WXJJ64", "AEB", "EUR", "bond", 110, 0.01, 0.05, "1.05", (1, 7), "0"),
]
# fmt: on

# Real splits; the period gets the synthetic fallback if none of these fall in it.
SPLITS = [("NVDA", date(2024, 6, 10), 10)]
FALLBACK_SPLIT = ("TSLA", 3)

BUY_WEIGHTS = {"dividend": 10, "growth": 10, "etf": 12, "bond": 8}
DEPOSITS = {"USD": Decimal("4500"), "EUR": Decimal("700")}
MIN_FEE = {"USD": Decimal("1.00"), "EUR": Decimal("1.25")}
SELL_PROBABILITY = 0.25
CONIDS = {"AAPL": "265598"}


def isin_is_valid(isin):
    """ISIN check digit (Luhn over the letters-as-numbers expansion)."""
    digits = "".join(str(int(c, 36)) for c in isin[:-1])
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 0:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return (10 - total % 10) % 10 == int(isin[-1])


def conid(index, symbol):
    return CONIDS.get(symbol, str(4100000 + 7919 * index))


def money(value):
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def fmt(value):
    text = f"{money(value):.2f}"
    return "0.00" if text == "-0.00" else text


def business_days(start, end):
    day = start
    while day <= end:
        if day.weekday() < 5:
            yield day
        day += timedelta(days=1)


def next_business_day(day):
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def month_end(year, month):
    first_next = date(year + (month == 12), month % 12 + 1, 1)
    return first_next - timedelta(days=1)


def long_date(day):
    return f"{MONTH_NAMES[day.month - 1]} {day.day}, {day.year}"


class Portfolio:
    """Cash, FIFO lots and the yearly statement rows of the simulation."""

    def __init__(self):
        self.cash = {"USD": Decimal(0), "EUR": Decimal(0)}
        self.lots = {i.symbol: [] for i in INSTRUMENTS}
        self.rows = {}

    def held(self, symbol):
        return sum(qty for qty, _ in self.lots[symbol])

    def add(self, year, section, row):
        self.rows.setdefault(year, {}).setdefault(section, []).append(row)


def simulate(end, seed):
    first_year = end.year - 2
    start = date(first_year, 1, 1)
    rng = random.Random(seed)
    for inst in INSTRUMENTS:
        if not isin_is_valid(inst.isin):
            raise ValueError(f"Invalid ISIN check digit for {inst.symbol}")

    by_symbol = {i.symbol: i for i in INSTRUMENTS}
    prices = {i.symbol: i.price for i in INSTRUMENTS}
    dps = {i.symbol: Decimal(i.dps) for i in INSTRUMENTS}
    closes = {}
    splits = {d: (s, r) for s, d, r in SPLITS if start <= d <= end}
    if not splits:
        symbol, ratio = FALLBACK_SPLIT
        splits[next_business_day(date(first_year + 1, 6, 15))] = (symbol, ratio)

    pf = Portfolio()
    trade_days = {}
    for year in range(first_year, end.year + 1):
        for month in range(1, 13):
            if date(year, month, 1) > end:
                break
            days = list(
                business_days(date(year, month, 1), min(month_end(year, month), end))
            )
            picks = sorted(rng.choice(days) for _ in range(rng.randint(10, 12)))
            for day in picks:
                trade_days.setdefault(day, 0)
                trade_days[day] += 1

    pay_days = {}
    for inst in INSTRUMENTS:
        if dps[inst.symbol] == 0:
            continue
        for year in range(first_year, end.year + 1):
            for month in inst.months:
                day = next_business_day(date(year, month, 15))
                if start <= day <= end:
                    pay_days.setdefault(day, []).append(inst.symbol)

    # Last business day of each statement period: the open positions and NAV date.
    closing_days = {
        year: max(
            business_days(date(year, 12, 1), min(date(year, 12, 31), end)), default=None
        )
        or max(business_days(end - timedelta(days=6), end))
        for year in range(first_year, end.year + 1)
    }
    first_trades = ["NVDA", "AAPL"]  # Held before the split and the first dividends.
    for day in business_days(start, end):
        year = day.year
        for inst in INSTRUMENTS:
            # Invented random walk; the sum of three uniforms approximates a normal.
            shock = (rng.random() + rng.random() + rng.random() - 1.5) * 2
            change = inst.drift / 252 + inst.vol / SQRT_252 * shock
            prices[inst.symbol] = max(1.0, prices[inst.symbol] * (1 + change))
            closes[inst.symbol] = money(prices[inst.symbol])

        if day.day <= 3 and day == next_business_day(date(day.year, day.month, 1)):
            for currency, amount in DEPOSITS.items():
                pf.cash[currency] += amount
                pf.add(
                    year,
                    "deposits",
                    [
                        currency,
                        day.isoformat(),
                        "Electronic Fund Transfer",
                        fmt(amount),
                    ],
                )

        if day in splits:
            symbol, ratio = splits[day]
            added = pf.held(symbol) * (ratio - 1)
            pf.lots[symbol] = [
                (qty * ratio, cost / ratio) for qty, cost in pf.lots[symbol]
            ]
            prices[symbol] /= ratio
            closes[symbol] = money(prices[symbol])
            dps[symbol] = dps[symbol] / ratio
            if added:
                inst = by_symbol[symbol]
                pf.add(
                    year,
                    "corporate",
                    [
                        "Stocks",
                        inst.currency,
                        day.isoformat(),
                        f"{(day - timedelta(days=3)).isoformat()}, 20:25:00",
                        f"{symbol}({inst.isin}) Split {ratio} for 1 ({symbol}, {inst.name}, {inst.isin})",
                        str(added),
                        "0",
                        "0",
                        "0",
                        "",
                    ],
                )

        for symbol in pay_days.get(day, []):
            held = pf.held(symbol)
            if not held:
                continue
            inst = by_symbol[symbol]
            gross = money(held * dps[symbol])
            per_share = f"{dps[symbol].normalize():f}"
            pf.cash[inst.currency] += gross
            pf.add(
                year,
                "dividends",
                [
                    inst.currency,
                    day.isoformat(),
                    f"{symbol}({inst.isin}) Cash Dividend {inst.currency} {per_share} per Share (Ordinary Dividend)",
                    fmt(gross),
                ],
            )
            rate = Decimal(inst.withholding)
            if rate:
                tax = money(gross * rate)
                pf.cash[inst.currency] -= tax
                pf.add(
                    year,
                    "withholding",
                    [
                        inst.currency,
                        day.isoformat(),
                        f"{symbol}({inst.isin}) US Tax Withholding",
                        fmt(-tax),
                    ],
                )

        for _ in range(trade_days.get(day, 0)):
            held_symbols = [s for s in pf.lots if pf.held(s)]
            if first_trades:
                inst = by_symbol[first_trades.pop(0)]
                sell = False
            elif held_symbols and rng.random() < SELL_PROBABILITY:
                inst = by_symbol[rng.choice(held_symbols)]
                sell = True
            else:
                weights = [BUY_WEIGHTS[i.kind] for i in INSTRUMENTS]
                inst = rng.choices(INSTRUMENTS, weights=weights)[0]
                sell = False
            if not trade(pf, rng, inst, day, closes[inst.symbol], sell):
                # Not enough cash for this buy: sell part of a holding instead.
                held_symbols = [s for s in pf.lots if pf.held(s)]
                inst = by_symbol[rng.choice(held_symbols)]
                trade(pf, rng, inst, day, closes[inst.symbol], True)

        if day == closing_days[year]:
            pf.rows.setdefault(year, {})["closing"] = snapshot(pf, closes)
    return pf


def trade(pf, rng, inst, day, price, sell):
    held = pf.held(inst.symbol)
    if sell:
        qty = min(held, max(1, int(held * (0.2 + 0.4 * rng.random()))))
    else:
        # A base amount plus part of the idle cash, so sale proceeds get reinvested.
        idle = max(Decimal(0), pf.cash[inst.currency] - Decimal(2000))
        budget = Decimal(300 + int(900 * rng.random())) + money(idle * Decimal("0.08"))
        qty = max(1, int(budget / price))
        while qty > 0 and qty * price + MIN_FEE[inst.currency] > pf.cash[inst.currency]:
            qty -= 1
        if qty == 0:
            return False
    fee = max(MIN_FEE[inst.currency], money(Decimal("0.005") * qty))
    value = money(qty * price)
    realized = Decimal(0)
    if sell:
        remaining = qty
        basis = Decimal(0)
        lots = pf.lots[inst.symbol]
        while remaining:
            lot_qty, lot_cost = lots[0]
            used = min(remaining, lot_qty)
            basis += used * lot_cost
            remaining -= used
            if used == lot_qty:
                lots.pop(0)
            else:
                lots[0] = (lot_qty - used, lot_cost)
        realized = value - fee - basis
        pf.cash[inst.currency] += value - fee
        signed, proceeds, row_basis, code = -qty, value, -basis, "C"
    else:
        pf.lots[inst.symbol].append((qty, (value + fee) / qty))
        pf.cash[inst.currency] -= value + fee
        signed, proceeds, row_basis, code = qty, -value, value + fee, "O"
    minute = 35 + int(380 * rng.random())
    stamp = f"{day.isoformat()}, {9 + minute // 60:02d}:{minute % 60:02d}:00"
    pf.add(
        day.year,
        "trades",
        [
            "Order",
            "Stocks",
            inst.currency,
            inst.symbol,
            stamp,
            str(signed),
            fmt(price),
            fmt(price),
            fmt(proceeds),
            fmt(-fee),
            fmt(row_basis),
            fmt(realized),
            "0.00",
            code,
        ],
    )
    return True


def snapshot(pf, closes):
    positions = []
    stock_usd = Decimal(0)
    for inst in INSTRUMENTS:
        qty = pf.held(inst.symbol)
        if not qty:
            continue
        basis = money(sum(q * c for q, c in pf.lots[inst.symbol]))
        value = money(qty * closes[inst.symbol])
        stock_usd += value * (EURUSD if inst.currency == "EUR" else 1)
        positions.append(
            [
                "Summary",
                "Stocks",
                inst.currency,
                inst.symbol,
                str(qty),
                "1",
                fmt(basis / qty),
                fmt(basis),
                fmt(closes[inst.symbol]),
                fmt(value),
                fmt(value - basis),
                "",
            ]
        )
    cash_usd = pf.cash["USD"] + pf.cash["EUR"] * EURUSD
    return {"positions": positions, "cash": money(cash_usd), "stock": money(stock_usd)}


SECTION_HEADERS = {
    "trades": [
        "Trades",
        "Header",
        "DataDiscriminator",
        "Asset Category",
        "Currency",
        "Symbol",
        "Date/Time",
        "Quantity",
        "T. Price",
        "C. Price",
        "Proceeds",
        "Comm/Fee",
        "Basis",
        "Realized P/L",
        "MTM P/L",
        "Code",
    ],
    "corporate": [
        "Corporate Actions",
        "Header",
        "Asset Category",
        "Currency",
        "Report Date",
        "Date/Time",
        "Description",
        "Quantity",
        "Proceeds",
        "Value",
        "Realized P/L",
        "Code",
    ],
    "deposits": [
        "Deposits & Withdrawals",
        "Header",
        "Currency",
        "Settle Date",
        "Description",
        "Amount",
    ],
    "dividends": ["Dividends", "Header", "Currency", "Date", "Description", "Amount"],
    "withholding": [
        "Withholding Tax",
        "Header",
        "Currency",
        "Date",
        "Description",
        "Amount",
    ],
}


def render_year(year, end, pf, prior):
    period_end = min(date(year, 12, 31), end)
    rows = pf.rows.get(year, {})
    closing = rows["closing"]
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["Statement", "Header", "Field Name", "Field Value"])
    w.writerow(
        ["Statement", "Data", "BrokerName", "Interactive Brokers Central Europe Zrt."]
    )
    w.writerow(["Statement", "Data", "Title", "Activity Statement"])
    w.writerow(
        [
            "Statement",
            "Data",
            "Period",
            f"{long_date(date(year, 1, 1))} - {long_date(period_end)}",
        ]
    )
    w.writerow(
        [
            "Statement",
            "Data",
            "WhenGenerated",
            f"{(period_end + timedelta(days=1)).isoformat()}, 10:00:00 EST",
        ]
    )
    w.writerow(["Account Information", "Header", "Field Name", "Field Value"])
    for field, value in [
        ("Name", HOLDER),
        ("Account", ACCOUNT),
        ("Account Type", "Individual"),
        ("Customer Type", "Individual"),
        ("Account Capabilities", "Cash"),
        ("Base Currency", "USD"),
    ]:
        w.writerow(["Account Information", "Data", field, value])

    total = closing["cash"] + closing["stock"]
    prior_total = prior["cash"] + prior["stock"]
    w.writerow(
        [
            "Net Asset Value",
            "Header",
            "Asset Class",
            "Prior Total",
            "Current Long",
            "Current Short",
            "Current Total",
            "Change",
        ]
    )
    for label, before, now in [
        ("Cash", prior["cash"], closing["cash"]),
        ("Stock", prior["stock"], closing["stock"]),
        ("Total", prior_total, total),
    ]:
        w.writerow(
            [
                "Net Asset Value",
                "Data",
                label,
                fmt(before),
                fmt(now),
                "0",
                fmt(now),
                fmt(now - before),
            ]
        )

    w.writerow(
        [
            "Open Positions",
            "Header",
            "DataDiscriminator",
            "Asset Category",
            "Currency",
            "Symbol",
            "Quantity",
            "Mult",
            "Cost Price",
            "Cost Basis",
            "Close Price",
            "Value",
            "Unrealized P/L",
            "Code",
        ]
    )
    for row in closing["positions"]:
        w.writerow(["Open Positions", "Data", *row])

    for key, header in SECTION_HEADERS.items():
        data = rows.get(key, [])
        if not data:
            continue
        w.writerow(header)
        for row in data:
            w.writerow([header[0], "Data", *row])

    used = {r[3] for r in rows.get("trades", [])} | {r[3] for r in closing["positions"]}
    used |= {r[2].split("(")[0] for r in rows.get("dividends", [])}
    w.writerow(
        [
            "Financial Instrument Information",
            "Header",
            "Asset Category",
            "Symbol",
            "Description",
            "Conid",
            "Security ID",
            "Underlying",
            "Listing Exch",
            "Multiplier",
            "Type",
            "Code",
        ]
    )
    for index, inst in enumerate(INSTRUMENTS):
        if inst.symbol in used:
            kind = "COMMON" if inst.kind in ("dividend", "growth") else "ETF"
            w.writerow(
                [
                    "Financial Instrument Information",
                    "Data",
                    "Stocks",
                    inst.symbol,
                    inst.name,
                    conid(index, inst.symbol),
                    inst.isin,
                    "",
                    inst.exchange,
                    "1",
                    kind,
                    "",
                ]
            )
    return out.getvalue()


def generate(end, seed):
    """Return {file name: CSV text} for the end date's year and the two years before."""
    pf = simulate(end, seed)
    files = {}
    prior = {"cash": Decimal(0), "stock": Decimal(0)}
    for year in range(end.year - 2, end.year + 1):
        files[f"{ACCOUNT}_{year}.csv"] = render_year(year, end, pf, prior)
        prior = pf.rows[year]["closing"]
    return files


def last_day_of_previous_month(today):
    return today.replace(day=1) - timedelta(days=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--end",
        type=date.fromisoformat,
        default=last_day_of_previous_month(date.today()),
        help="Last day covered (default: end of the previous month).",
    )
    parser.add_argument(
        "--seed", type=int, default=2026, help="Random seed (default: 2026)."
    )
    parser.add_argument(
        "--out", type=Path, default=Path("sample_statements"), help="Output folder."
    )
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    for name, text in generate(args.end, args.seed).items():
        (args.out / name).write_text(text, encoding="utf-8", newline="")
        print(f"Wrote {args.out / name}")


if __name__ == "__main__":
    main()
