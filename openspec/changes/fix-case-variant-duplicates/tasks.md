# Tasks

## 1. Duplicate detection

- [x] 1.1 Add `src/duplicates.py` with the case-variant signature, duplicate finder and unmatched-inventory hint; verify with `pytest tests/test_duplicates.py`
- [x] 1.2 Skip case-variant duplicates in `save_to_database` (batch and existing rows) and count them as skipped; verify with a new test in `tests/test_import_integrity.py` and unchanged `tests/test_mobile_fixtures.py`
- [x] 1.3 Add `tools/dedupe_transactions.py` (preview by default, `--apply` deletes in one transaction); verify with a test on an encrypted test database

## 2. Actionable errors

- [x] 2.1 Print diagnostic and next-step hint without traceback in the tax calculation CLI; verify with a CLI test
- [x] 2.2 Catch `CalculationError` and invalid planned-sales items in `run_coverage`; verify with CLI tests
- [x] 2.3 Return 422 with the diagnostic from the GUI `/coverage` endpoint; verify with a test in `tests/test_api.py`

## 3. Coverage isolation

- [x] 3.1 Restrict coverage FIFO to the requested ticker's corporate-action component and keep descriptions; verify with tests for an unrelated broken instrument and merger carry-over

## 4. Docs and checks

- [x] 4.1 Document the planned-sales JSON format and the duplicate cleanup in `README.md` and `WIKI_CONTENT.md`
- [x] 4.2 Run `black --check .`, flake8 and `pytest -v`; all pass

## Workflow follow-up

- Sync specs and archive the change after the PR is merged.
