# Sample statements

Fictional IBKR Activity Statements for trying the project without your own
reports. They are **generated**, not derived from anyone's statements:

- account holder `Demo User`, account `U12345678`;
- 25 real, publicly listed instruments (dividend stocks, growth stocks, equity
  ETFs and bond ETFs, in USD and EUR) with **invented prices**;
- 10–12 trades a month (mostly buys), monthly deposits, dividends with
  withholding tax, the NVDA 10-for-1 split of June 2024, open positions and
  net asset value.

The numbers are not market data and are not tax advice. Real NBP rates are
still downloaded during the import.

## Try the project

```bash
cp sample_statements/*.csv data/
python main.py --import-data          # or: make import (Docker)
python main.py --target-year 2025 --export-excel --export-pdf
```

Then open the dashboard or the portal (`python gui/backend/api.py`, or
`make up` with Docker). Use a separate database (`DATABASE_PATH`) if you
already keep your own data in this checkout, and remove the sample files from
`data/` before importing your real statements.

## Regenerate

The files cover the end date's year and the two years before it. They were
created with:

```bash
python tools/generate_sample_statements.py --end 2026-11-30 --seed 2026
```

The same seed and end date always give the same files
(`tests/test_sample_statements.py` checks this). To move the samples to a new
year, run it with a new `--end` and update `END` and `YEARS` in that test.
