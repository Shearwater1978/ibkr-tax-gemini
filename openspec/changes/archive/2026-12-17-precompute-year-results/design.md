# Design

## Context

`GET /calculate/{year}` reads transactions up to 31 December, runs FIFO with NBP rates (now stored, see `persist-nbp-rates`), writes Excel and PDF, and builds the dashboard response. The portal calls import, then years, then calculate on every start.

## Goals / Non-Goals

**Goals:** show unchanged results without recalculating; never show a result that differs from a fresh calculation; keep the response shape.

**Non-Goals:** caching the CLI path; caching broker NAV (read from CSV files) or year-end FX (changes daily for the current year); background workers.

## Decisions

1. **Store the response payload, not raw FIFO objects.** `src/year_results.py` builds the calculation part of the response (`by_ticker`, `dividends`, `sales`, `inventory`, `summary`, `diagnostics`) and stores it as JSON in `year_results`. Fresh payloads go through the same JSON round trip, so stored and fresh results are identical. Excel/PDF need raw results and are rebuilt on open, which takes well under a second with stored rates.
2. **Fingerprint = transactions read by the year + `CALCULATION_VERSION`.** SHA-256 over the rows of `get_trades_for_calculation(year)` (sorted by row id, all columns) and a version constant bumped on calculation changes. Later-year imports do not touch earlier years; earlier corrections invalidate every later year automatically. *Alternative:* a global "dirty" flag — rejected: recalculates all years on any import and misses code changes.
3. **Deterministic errors are stored, NBP errors are not.** `UNMATCHED_SELL` and other `CalculationError`s depend only on data; `NBPRateError` depends on the network and is raised without storing.
4. **API keeps its injection points.** The API passes its own `process_yearly_data` reference, so existing tests that patch it keep working; storage failures fall back to a fresh calculation.
5. **Precompute after every import path.** `refresh_after_import` (rates, then all years) runs after CSV import and both IB syncs; one failing year never fails the import.
6. **Portal start order.** Years → stored result → background import → refresh only when `inserted > 0` (or when there was no year before). Background refresh keeps the user's selected year and page.

## Risks / Trade-offs

- [A calculation change without a version bump serves stale results] → documented in SPECIFICATION.md; tests compare stored and fresh payloads.
- [Precompute adds time to import] → FIFO per year with stored rates is milliseconds; NBP prefetch runs first.

## Migration Plan

`year_results` is created by `initialize_schema`. The next import stores all years; before that each year is stored on first view. Rollback: older versions ignore the table.
