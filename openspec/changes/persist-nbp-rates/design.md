# Design

## Context

`src/nbp.py` keeps `{(currency, year, month): {date: rate}}` in `_MONTHLY_CACHE` and fills it with one NBP range request per month. The T-1 search walks back up to 10 days and may touch the previous month.

## Goals / Non-Goals

**Goals:** no NBP request for months already stored; download at import time; identical results.

**Non-Goals:** changing the T-1 rule or rate selection; storing calculation results (next change); refreshing the in-memory current month in a long-running backend.

## Decisions

1. **Storage sits beside the cache, not inside the lookup.** `nbp.py` stays database-free: it records which months it fetched (`_FETCHED_MONTHS`), accepts stored months (`seed_month_cache`) and hands back final fetched months (`take_final_fetched_months`). `src/rate_store.py` moves months between that cache and the database (`persistent_rates` context manager). *Alternative:* query the database inside `get_nbp_rate` — rejected: couples the rate rule to the DB and opens connections per month.
2. **Month-level completeness.** A month is stored only when it has ended (`nbp_rate_months` marks it, even if NBP returned no rates). The current month is fetched again on the next run.
3. **Rates stored as text.** Reading back `Decimal(text)` gives exactly the value NBP published, so results are identical.
4. **Prefetch uses the calculation's own rule.** `needs_exchange_rate` moves from inline code to a function in `processing.py`; prefetch calls `get_nbp_rate` for each needed (currency, date) plus year-end USD/EUR, so it loads exactly the months the T-1 lookup touches.
5. **The database is a cache for rates.** Failure to read or write stored rates prints a warning and falls back to NBP; it never blocks a calculation or import. Prefetch stops at the first NBP error to avoid a timeout per month offline.

## Risks / Trade-offs

- [NBP corrects a published rate after month end] → extremely rare; the stored value is the one used in earlier reports, which keeps results reproducible.
- [Existing databases have no stored rates] → the next import or calculation fills them; nothing to migrate.

## Migration Plan

Tables are created by `initialize_schema`. After updating, run `python main.py --import-data` once to fill rates.
