# Proposal

## Why

IBKR exports of the same period can describe one corporate action with different letter case (for example `59 FOR 500` and `59 for 500`). The import deduplication key hashes the description verbatim, so both records are stored, and FIFO later fails with `UNMATCHED_SELL` because the same shares are removed twice. The failure also blocks the FIFO coverage preflight for unrelated tickers, and the CLI shows a Python traceback instead of an actionable message.

## What Changes

- Import skips a trade or corporate-action record whose fields match an already imported or batched record and whose description differs only by letter case or whitespace. The stored `SourceKey` hash is unchanged, so mobile parity keys stay valid.
- New maintenance tool `tools/dedupe_transactions.py` finds such duplicates already stored in the database; it only reports by default and deletes them with `--apply`.
- When a calculation or coverage check fails on unmatched inventory, the CLI prints the diagnostic without a traceback and suggests the next step: run the cleanup tool when case-variant duplicates exist, otherwise import the missing broker history.
- FIFO coverage evaluates each requested ticker using only the history of that ticker and of instruments linked to it through corporate actions, so a broken unrelated instrument no longer blocks the check. Coverage now keeps corporate-action descriptions, so merger cost carry-over works the same way as in the normal calculation.
- Coverage input errors (unexpected keys in the planned-sales JSON file) and calculation errors are reported without a traceback; the GUI `/coverage` endpoint returns 422 with the diagnostic instead of "Database is unavailable".
- README and wiki document the planned-sales JSON file format and the duplicate cleanup procedure.

## Capabilities

### New Capabilities
- `transaction-import`: deduplication of imported broker records, including case-variant duplicates and cleanup of duplicates already stored.

### Modified Capabilities
- `calculation-reliability`: unmatched-inventory failures become actionable (no traceback, next-step hint).
- `fifo-coverage-check`: per-instrument isolation, documented planned-sales file format, error reporting without traceback in CLI and GUI.

## Impact

- Code: `src/parser.py` (import), new `src/duplicates.py`, `src/fifo_coverage.py`, `main.py`, `gui/backend/api.py`, new `tools/dedupe_transactions.py`.
- Tests: `tests/test_import_integrity.py`, `tests/test_fifo_coverage.py`, new tests for duplicates and CLI error handling.
- Docs: `README.md`, `WIKI_CONTENT.md`.
- No change to FIFO matching, NBP rates, `SourceKey` hashing or mobile parity fixtures.
