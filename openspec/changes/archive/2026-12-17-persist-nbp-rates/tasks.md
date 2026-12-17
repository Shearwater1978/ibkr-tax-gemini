# Tasks

## 1. Storage

- [x] 1.1 Add `nbp_rate_months` / `nbp_rates` tables and load/save methods to `DBConnector`; verify with `tests/test_rate_store.py::test_months_round_trip_exactly`
- [x] 1.2 Track fetched months and accept stored months in `src/nbp.py`; verify with rate store tests

## 2. Use stored rates

- [x] 2.1 Add `src/rate_store.py` (`persistent_rates`, `prefetch_rates`, `refresh_rates`); verify offline calculation and identical results in `tests/test_rate_store.py`
- [x] 2.2 Refresh rates after CSV import and both IB syncs; use stored rates in CLI and API calculation; verify with `tests/test_ib_sync.py` and the full suite

## 3. Docs and checks

- [x] 3.1 Update README, wiki, SPECIFICATION.md and the AGENTS.md invariant
- [x] 3.2 `black --check .`, flake8 and `pytest` pass

## Workflow follow-up

- Sync specs and archive the change after the PR is merged.
