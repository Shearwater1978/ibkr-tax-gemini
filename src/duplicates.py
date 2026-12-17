# src/duplicates.py
"""Records repeated across broker exports with only letter case or spacing changed.

IBKR exports of one period can describe the same corporate action as
"59 FOR 500" in one file and "59 for 500" in another. The import key
(SourceKey) hashes the description verbatim and is shared with the mobile
clients, so it cannot absorb such variants; this module detects them on the
stored row representation instead.
"""

from typing import Any, Dict, Iterable, List, Optional

INCOME_EVENT_TYPES = {"DIVIDEND", "TAX"}
CLEANUP_COMMAND = "python tools/dedupe_transactions.py"

STORED_COLUMNS = (
    "Date",
    "EventType",
    "Ticker",
    "Quantity",
    "Price",
    "Currency",
    "Amount",
    "Fee",
    "Description",
    "SourceKey",
    "SplitRatio",
    "ISIN",
    "Conid",
    "InstrumentDescription",
)


def normalize_description(text: Any) -> str:
    return " ".join(str(text or "").split()).casefold()


def _number(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    return float(value)


def case_variant_signature(row: Dict[str, Any]) -> Optional[tuple]:
    """Stored fields with the description normalized; None for income rows.

    Dividend and tax rows store a fixed description, so variants of their
    source text cannot be told apart and are left out.
    """
    if row.get("EventType") in INCOME_EVENT_TYPES:
        return None
    return (
        row.get("Date"),
        row.get("EventType"),
        row.get("Ticker"),
        _number(row.get("Quantity")),
        _number(row.get("Price")),
        row.get("Currency"),
        _number(row.get("Amount")),
        _number(row.get("Fee")),
        _number(row.get("SplitRatio")),
        normalize_description(row.get("Description")),
    )


class CaseVariantIndex:
    """Remembers the first literal description seen for each signature.

    A row is a duplicate only when its literal description differs from the
    first one: rows with identical text are left to SourceKey, which may
    rightly treat them as distinct.
    """

    def __init__(self):
        self._first_description = {}

    def is_duplicate(self, row: Dict[str, Any]) -> bool:
        signature = case_variant_signature(row)
        if signature is None:
            return False
        description = row.get("Description") or ""
        first = self._first_description.setdefault(signature, description)
        return first != description


def stored_row(record: tuple) -> Dict[str, Any]:
    """Map a save_to_database insert tuple to its column names."""
    return dict(zip(STORED_COLUMNS, record))


def find_case_variant_duplicates(
    rows: Iterable[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Rows to drop, keeping the earliest stored variant of each record."""
    index = CaseVariantIndex()
    ordered = sorted(rows, key=lambda row: row.get("TradeId") or 0)
    return [row for row in ordered if index.is_duplicate(row)]


def unmatched_inventory_hint(rows: Iterable[Dict[str, Any]], diagnostic) -> List[str]:
    """Next-step lines for an UNMATCHED_SELL diagnostic; empty for other codes."""
    if getattr(diagnostic, "code", None) != "UNMATCHED_SELL":
        return []
    duplicates = find_case_variant_duplicates(rows)
    if duplicates:
        related = sum(1 for row in duplicates if row.get("Ticker") == diagnostic.ticker)
        return [
            f"Found {len(duplicates)} duplicate record(s) that differ only by letter "
            f"case or spacing in the description ({related} for {diagnostic.ticker}).",
            "They usually come from overlapping broker exports. Review them with:",
            f"  {CLEANUP_COMMAND}",
            "then remove them with:",
            f"  {CLEANUP_COMMAND} --apply",
        ]
    return [
        "No duplicate records found. The imported history probably lacks "
        f"acquisitions of {diagnostic.ticker} before {diagnostic.date}: "
        "import broker statements that cover them."
    ]
