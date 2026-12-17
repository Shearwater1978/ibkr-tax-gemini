# Tasks

## 1. Stored results

- [x] 1.1 Add `year_results` table and access methods to `DBConnector`; verify with `tests/test_year_results.py`
- [x] 1.2 Add `src/year_results.py` (fingerprint, payload, `result_for_year`, `precompute_years`, `refresh_after_import`); verify reuse, invalidation, stored diagnostics, NBP errors not stored, fallback

## 2. Integration

- [x] 2.1 Run `refresh_after_import` after CSV import and both IB syncs; verify with `tests/test_ib_sync.py`
- [x] 2.2 Serve `/calculate` from stored results; generate Excel/PDF in `/open/{type}/{year}`; verify with `tests/test_api.py` and API tests in `tests/test_year_results.py`
- [x] 2.3 Portal start order, background refresh and Open buttons in `gui/ui/index.html`; verify inline scripts with `node --check` and manually in the GUI
- [x] 2.4 Load the year on selection and remove the Calculate button; errors switch to Workspace; verify manually in the GUI

## 3. Test safety, docs and checks

- [x] 3.1 Isolate every test from the real database (`tests/conftest.py`) and from launching viewers (`tests/test_api.py`)
- [x] 3.2 Update README, wiki and SPECIFICATION.md
- [x] 3.3 `black --check .`, flake8 and `pytest` pass

## Workflow follow-up

- Sync specs and archive the change after the PR is merged.
