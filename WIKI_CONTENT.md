# IBKR Tax Calculator (PIT-38 Poland)

**Current release: v2.2.0**

Local Python and Electron application for importing Interactive Brokers
Activity Statements or Flex Query reports, calculating FIFO capital gains and
dividends for Polish tax residents, and producing Excel/PDF reports.

This file is the source draft for the project GitHub Wiki. After review and
merge, copy its content to the Wiki manually.

## Features

- Local SQLCipher database with AES-256 encryption.
- Parser for IBKR Activity Statements and Flex Query CSV reports.
- Idempotent imports with duplicate detection and import summaries.
- ISIN and broker contract identity tracking, with remapped tickers isolated into separate FIFO histories.
- FIFO matching for buys, sells, transfers, splits, and supported corporate actions.
- Official NBP exchange rates using the previous-working-day rule.
- Excel and PDF report generation.
- FIFO coverage preflight for checking planned sales before a real sale is recorded.
- Electron desktop dashboard backed by a local FastAPI service.

## Installation

Requirements: Python 3.10+, a working SQLCipher driver, and Node.js for the
desktop GUI.

```bash
git clone https://github.com/Shearwater1978/ibkr-tax-gemini.git
cd ibkr-tax-gemini
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```ini
SQLCIPHER_KEY=your_secret_key
DATABASE_PATH=db/ibkr_history.db.enc
```

The key must be non-empty. The application refuses to use a plaintext SQLite
database in place of the configured encrypted database.

## Project Structure

```text
project-root/
|- main.py                         CLI entry point
|- WIKI_CONTENT.md                 Wiki source draft
|- requirements.txt                Python runtime dependencies
|- requirements-dev.txt            Test, lint and format tools
|- Dockerfile, compose.yaml        Local Docker image (portal and CLI)
|- Makefile                        Docker shortcuts (`make help`)
|- data/                           Imported broker CSV files and fixtures
|- db/                             Encrypted local database files
|- output/                         Generated Excel/PDF reports
|- src/
|  |- parser.py                    CSV parsing and normalization
|  |- db_connector.py              SQLCipher database access
|  |- processing.py                Tax and event processing
|  |- fifo.py                      FIFO inventory and realized gains
|  |- instrument_identity.py       Legacy identity resolution and change detection
|  |- fifo_coverage.py             Non-destructive coverage preflight
|  |- duplicates.py                Case-variant duplicate detection and hints
|  |- nbp.py                       NBP exchange-rate lookup and caching
|  |- rate_store.py                NBP rates stored in the database
|  |- year_results.py              Per-year results stored at import
|  |- excel_exporter.py            Excel output
|  `- report_pdf.py                PDF output
|- gui/
|  |- backend/api.py               FastAPI adapter
|  `- ui/index.html                Electron dashboard
|- tools/
|  |- change_key.py                SQLCipher key rotation
|  `- dedupe_transactions.py       Preview/remove case-variant duplicate records
`- tests/                          Pytest suite
```

## Import Data

Place IBKR CSV reports in `data/`, then import them from the project root:

```bash
python main.py --import-data
```

The import scans `data/*.csv`, normalizes supported records, ignores duplicate
records, and stores transactions in the encrypted database. Keep all historical
reports: FIFO cost basis may require purchases from earlier years. Import
summaries include counts for identity-resolved and unresolved records. Re-imports
update ISIN/conid metadata in place without changing transaction deduplication.
A record that repeats an already imported trade or corporate action and differs
only by letter case or spacing in its description (for example `59 FOR 500` and
`59 for 500` from overlapping exports) is also skipped as a duplicate.

## Calculate Reports

Run a tax calculation for a year:

```bash
python main.py --target-year 2024 --export-pdf --export-excel
```

The calculation reads imported transactions through the requested year,
applies FIFO matching and NBP conversion, and writes reports under `output/`.
If an NBP rate is unavailable or a sale cannot be matched, the calculation
returns a diagnostic rather than presenting incomplete tax totals as valid.
When one ticker has multiple ISINs, the calculation reports the dated identity
boundary and keeps each identity's FIFO lots separate. Sales cannot consume lots
from another ISIN. Legacy rows without an ISIN are assigned to that ticker's
earliest observed identity.

## FIFO Coverage Preflight

Coverage is evidence for planning a possible sale. It does **not** calculate
tax, calculate profit, create a simulated sale, or persist a `SELL` transaction.

### CLI

Check one asset using a repeated structured argument:

```bash
python main.py --planned-sale AAPL:10:2024-12-31
```

Check multiple assets and request machine-readable JSON:

```bash
python main.py \
  --planned-sale AAPL:10:2024-12-31 \
  --planned-sale MSFT:5:2024-12-31 \
  --coverage-output json
```

Alternatively, provide a JSON file containing an array of objects:

```json
[
  {"ticker": "AAPL", "quantity": 10, "as_of": "2024-12-31"},
  {"ticker": "MSFT", "quantity": 5, "as_of": "2024-12-31"}
]
```

```bash
python main.py --coverage-file planned-sales.json --coverage-output json
```

File rules:

- Each object has exactly the keys `ticker`, `quantity`, and `as_of`; any other
  key is rejected with an error.
- `ticker` contains only letters and digits, case-insensitive; aliases are
  applied (`TOT` -> `TTE`, `FB` -> `META`).
- `quantity` is a positive number or a numeric string; `as_of` is `YYYY-MM-DD`.
- A ticker may appear only once. `--coverage-file` and `--planned-sale` can be
  combined; their items are merged and must not repeat a ticker.

Each ticker is checked against its own history and the instruments it came
from through corporate actions, so a broken unrelated instrument does not block
the check. If the ticker's own history cannot be matched, the CLI prints the
`UNMATCHED_SELL` diagnostic with a next step (see Troubleshooting).

Each result contains the ticker, requested quantity, available quantity,
missing quantity, as-of date, status, history indicator, and FIFO lot evidence.
Statuses are:

- `COVERED`: available quantity is at least the requested quantity.
- `PARTIAL`: some quantity is available, but the request is not fully covered.
- `NOT_COVERED`: no quantity is available.

`history_found: false` distinguishes missing broker history from imported
history that simply has no remaining holdings. Lot evidence is listed oldest
first and includes acquisition date, quantity contribution, and source identity
when available, including the ISIN active on the as-of date.

### API

The local backend exposes `POST /coverage`:

```json
{
  "planned_sales": [
    {"ticker": "AAPL", "quantity": 10, "as_of": "2024-12-31"}
  ]
}
```

The response contains an overall status and one structured result per ticker.
The endpoint only reads imported history and does not modify calculation data.
Invalid input returns 422 with a message. If the requested ticker's history
cannot be matched, the endpoint returns 422 with the diagnostic fields (`code`,
`ticker`, `date`, `quantity`, `isin`, ...) and a `hint` list with the next step.

### Desktop GUI

The dashboard includes a FIFO Coverage Preflight section. Enter the same JSON
array of planned sales, run the check, and review requested, available, missing,
as-of, status, and FIFO lot columns. Empty-history and incomplete-result states
are shown explicitly.

## Calculation Logic

### FIFO

The engine consumes the oldest available acquisition lots first. Splits adjust
lot quantity and unit price while preserving total cost. Transfers and
supported corporate actions adjust inventory without treating them as ordinary
taxable sales.

### NBP Rates

For non-PLN events, the application uses the official NBP rate from the last
working day before the event. Rates are fetched in monthly batches; completed
months are stored in the encrypted database during import and reused by every
later calculation, so archive years never require a new NBP request. The current
month is not stored as final and is requested again in the next run.

### Upgrading an Existing Database

Databases created before NBP rates were stored need no migration step. The
tables `nbp_rate_months` and `nbp_rates` are created automatically when the
updated application first opens the database; `transactions` is not changed.
Run `python main.py --import-data` once with network access to download and
store the rates for all stored years. The import prints
`WARNING: NBP rates were not fully downloaded ...` if NBP could not be reached;
otherwise every needed rate is stored. A calculation of a past year then works
without network access. The same import also stores the results of every year in
the automatically created `year_results` table; until then a year is calculated
and stored the first time the dashboard opens it. Older application versions
ignore the new tables. If the database is lost, recreate it from the reports
with `--import-data`; the rates are downloaded and the results stored again.

### Dividends and Withholding Tax

Dividend and withholding-tax rows are linked by date, ticker, and ISIN. Reports
show gross dividend amounts and tax withheld in PLN when the required data is
present.

## Reports

### Excel

The Excel workbook includes summary metrics, realized sales and FIFO lot
matches, dividends, and open inventory lots. When a ticker has multiple ISINs,
history rows include ISIN and an `Identity Changes` sheet lists the previous
ISIN, new ISIN, and change date. The ticker summary remains one row per ticker.

### PDF

The PDF contains a cover, portfolio holdings, filtered trade history, dividend
summary, identity-change disclosure when applicable, and PIT-38 helper figures.
It is an analysis and preparation aid, not a guarantee that a tax filing is
legally correct.

## Desktop GUI

Install and start the Electron dashboard:

```bash
cd gui
npm install
npm start
```

The Electron shell starts the local backend at `127.0.0.1:8000`, waits for the
health endpoint, and uses the same encrypted database and report files as the
CLI. It uses a single window: a click on a ticker shows the ticker page in
place with the top bar still available, and **← Back**, the **Tax Architect**
link or `Esc` returns to the previous view
(in a browser the ticker page opens in a new tab).
The **Tickers** tile counts the tickers with sales or dividends in the year.
Hovering a slice of the Dashboard chart names its ticker (the grey slice groups
the rest); when the ticker table has more rows, a **↓ N more** button at its
bottom scrolls it.

On start the dashboard shows the stored results of the latest year at once and
then imports `data/` in the background; it refreshes only if the import added
records. Every import calculates all years and stores the results (table
`year_results`). A stored result is reused while the transactions up to that
year's 31 December and the calculation version are unchanged; otherwise the year
is recalculated. A blocking diagnostic such as `UNMATCHED_SELL` is stored too;
temporary NBP errors are not. **Open Excel** / **Open PDF** create the report
from the current data and then open it; the CLI exports are unchanged.

## Docker

The portal and the CLI can run in a local Docker image instead of a local
Python and Node installation. Create `.env` with `SQLCIPHER_KEY`, put the
statements in `data/`, then:

```bash
make build
make up            # portal at http://127.0.0.1:8000/
make import        # import data/
make report YEAR=2025
make help          # all targets
```

Every Make target is a plain `docker compose` command; the README lists them
for hosts without `make`. `data/` (read-only), `db/` and `output/` are mounted
from the project folder and `.env` is passed at start; the build context is an
allow-list of code, so no personal data or key enters the image. The image
uses SQLCipher 4, so an existing database opens with the same key (set
`DB_FILE` if its name is not `ibkr_history.db.enc`). The portal is published
on `127.0.0.1` only and the process does not run as root.

In the container reports are downloaded through the browser, and only CSV
statement import is available: Electron and the IB live and IB Web API
integrations are not part of it. The backend settings behind this are
`API_HOST`, `REPORT_DELIVERY` (`open` or `download`) and `IB_INTEGRATIONS`;
outside Docker their defaults keep the usual behavior.

## Security and Data Handling

- Financial history is stored in the configured SQLCipher database.
- Keep `.env`, `SQLCIPHER_KEY`, and database backups private.
- Do not commit real broker reports, keys, or unredacted financial output.
- Losing the encryption key makes the database unreadable; re-importing files
  requires the original reports.

## Troubleshooting

- **SQLCipher connection failed:** verify the SQLCipher dependency, `DATABASE_PATH`,
  and a non-empty `SQLCIPHER_KEY`.
- **No data found:** place reports in `data/` and run `python main.py --import-data`.
- **Unmatched sale (`UNMATCHED_SELL`):** follow the hint printed below the error.
  If duplicate records were found, back up the database and run
  `python tools/dedupe_transactions.py` to review them, then
  `python tools/dedupe_transactions.py --apply` to delete them (the earliest
  record of each group is kept). Otherwise import the complete acquisition
  history, not only the current tax year; use FIFO coverage preflight before
  relying on a planned sale.
- **Missing NBP rate:** verify network access to the NBP API and run
  `python main.py --import-data` (it stores the missing rates) or retry the
  calculation.
- **PDF generator unavailable:** install the dependencies from `requirements.txt`.
- **GUI backend unavailable:** start the GUI from the repository's `gui/`
  directory and check that port `8000` is free.

## Disclaimer

Educational purpose only. This project is not financial, legal, or tax advice.
Review imported data, calculations, and generated reports with a qualified tax
professional before filing.
