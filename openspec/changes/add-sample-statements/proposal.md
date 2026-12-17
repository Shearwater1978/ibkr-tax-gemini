# Proposal

## Why

New users cannot try the project without their own IBKR statements, and the tracked examples (`example_reports_2020_2024/`) are small (16 trades in five years) and end in 2024. A realistic, clearly fictional set for recent years lets anyone import, calculate and browse the portal in minutes, without exposing anyone's real portfolio.

## What Changes

- New `tools/generate_sample_statements.py` builds fictional IBKR Activity Statement CSV files, one per year, for the current year and the two previous years. It is deterministic (seed and end date) and needs no network.
- The portfolio has 25 real, publicly listed instruments (dividend stocks, growth stocks, equity ETFs and bond ETFs, in USD and EUR) with invented prices. Each month has 10–12 trades, mostly buys; sales never exceed the holding. Dividends with withholding tax, monthly deposits, a stock split, open positions and net asset value are included.
- The account holder and number are fictional (`Demo User`, `U12345678`); nothing is derived from real statements.
- The generated files replace `example_reports_2020_2024/` in a new `sample_statements/` folder with a short README; tests that used the old files move to the new ones.
- README and wiki explain how to try the project on the samples (locally and with Docker).

## Capabilities

### New Capabilities

- `sample-statements`: the generated sample statements, their generator and what they must contain.

### Modified Capabilities

None.

## Impact

- New: `tools/generate_sample_statements.py`, `sample_statements/` (generated CSV files and README), `tests/test_sample_statements.py`.
- Removed: `example_reports_2020_2024/`.
- Changed: `tests/test_parser.py`, `tests/test_ib_normalizer.py` (new file paths), `.gitignore` and `.gitattributes` (track the generated CSV files and mark them as generated), README, wiki.
- No change to application code, tax logic or the database.
