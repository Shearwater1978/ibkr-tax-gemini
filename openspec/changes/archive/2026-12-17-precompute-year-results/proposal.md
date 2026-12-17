# Proposal

## Why

The dashboard calculates the latest year on every start (FIFO, rates, Excel and PDF files) after re-importing all statements, so the user waits for a result that has not changed since the last import.

## What Changes

- After every import (CSV, IB live sync, IB Web API sync) the results of every year with data are calculated and stored in the encrypted database, including a blocking diagnostic such as `UNMATCHED_SELL`.
- `GET /calculate/{year}` returns the stored result while the year's transactions and the calculation version are unchanged; otherwise it calculates, stores and returns. The response shape stays the same; year-end FX rates and broker NAV are still read on each request.
- **BREAKING (API behavior):** `/calculate` no longer writes Excel and PDF files. `excel_available` / `pdf_available` say whether the export can be produced; `GET /open/{excel|pdf}/{year}` generates the file and then opens it.
- The portal shows the stored results on start first and imports afterwards; when the import adds records it refreshes the dashboard.
- Selecting a year loads its results at once; the separate Calculate button is removed.
- README and wiki describe stored results, the Open buttons and what happens to an existing database.

## Capabilities

### New Capabilities
- `year-results`: stored per-year calculation results, when they are produced and when they are valid.

### Modified Capabilities
- `gui-api`: report availability and on-demand export; calculation served from stored results.
- `web-portal`: start-up order (stored results first, import afterwards); year selection loads results, no Calculate button.
- `desktop-dashboard`: calculation workflow driven by year selection.

## Impact

- Code: new `src/year_results.py`, `src/db_connector.py` (table and access), `main.py` (import hooks), `gui/backend/api.py`, `gui/ui/index.html`.
- Tests: new `tests/test_year_results.py`; `tests/test_api.py` export expectations; `tests/test_ib_sync.py` isolation.
- Schema: new table `year_results`, created automatically. CLI `--target-year` and its exports are unchanged. Mobile clients are not affected.
