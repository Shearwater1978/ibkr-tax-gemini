# Proposal

## Why

NBP rates are cached only in process memory, so every backend or CLI start downloads them again month by month, and the dashboard waits for those requests on start. Rates of completed months never change, so asking NBP for them again is unnecessary.

## What Changes

- Completed-month NBP rates are stored in the encrypted database (new tables `nbp_rate_months`, `nbp_rates`) and read from it by every calculation.
- Import (CSV, IB live sync, IB Web API sync) downloads and stores every rate the stored transactions and the year-end dashboard rates need. Without network the import still succeeds and warns; the calculation fetches what is missing.
- The current month is not stored, because NBP still publishes rates for it.
- The T-1 rule, the rates used and the calculation results are unchanged.
- AGENTS.md invariant updated: the monthly cache lives in the database, not in `cache/`.

## Capabilities

### New Capabilities

### Modified Capabilities
- `calculation-reliability`: exchange rates of completed months come from persistent storage once downloaded.

## Impact

- Code: `src/nbp.py`, new `src/rate_store.py`, `src/db_connector.py` (schema and rate access), `src/processing.py` (shared rate-need rule), `main.py`, `gui/backend/api.py`.
- Tests: new `tests/test_rate_store.py`; `tests/test_ib_sync.py` isolates the refresh.
- Docs: README, wiki, SPECIFICATION.md, AGENTS.md.
- Schema: two new tables, created automatically; no change to `transactions`. Mobile clients are not affected.
