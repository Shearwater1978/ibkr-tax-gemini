# Tasks

## 1. Generator and samples

- [x] 1.1 Add `tools/generate_sample_statements.py` (seed, end date, output folder; no network; ISIN check digits validated)
- [x] 1.2 Generate `sample_statements/` for the current and two previous years, with a README that records the command
- [x] 1.3 Track the CSV files in git and mark them as generated

## 2. Tests

- [x] 2.1 `tests/test_sample_statements.py`: regeneration equals the committed files; monthly trade counts and buy/sale balance; no oversold position; import and calculation of every year with mocked NBP rates
- [x] 2.2 Move `tests/test_parser.py` and `tests/test_ib_normalizer.py` to the new files; remove `example_reports_2020_2024/`

## 3. Docs and checks

- [x] 3.1 README and wiki: trying the project on the samples (local and Docker), regenerating them
- [x] 3.2 `openspec validate --strict`, `black --check .`, flake8 and `pytest` pass
