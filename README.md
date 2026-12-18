# 🇵🇱 IBKR Tax Calculator (PIT-38 Poland) v3.1.0

**Automated Capital Gains & Dividend Tax Calculator for Polish Residents using Interactive Brokers.**

![Python](https://img.shields.io/badge/Python-3.12-blue)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
![Security](https://img.shields.io/badge/Security-SQLCipher%20AES--256-red)
![Version](https://img.shields.io/badge/Release-v3.1.0-orange)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/Shearwater1978/ibkr-tax-gemini/badge)](https://scorecard.dev/viewer/?uri=github.com/Shearwater1978/ibkr-tax-gemini)

![Demo: import with Docker, then the portal and the PDF report on the sample statements](docs/demo.gif)

*The portal on the fictional [sample statements](sample_statements/).*

## 🚀 Key Features

* **Privacy First:** All financial data is stored in a local **SQLCipher (AES-256)** encrypted database.
    The SQLCipher driver and a non-empty `SQLCIPHER_KEY` are required; the application refuses plaintext SQLite.
* **Universal Parser:** Supports both **Activity Statements** and **Flex Queries**.
* **Smart NBP Rates:** T-1 rule compliant, fetched in monthly batches and stored in the encrypted database, so completed months are downloaded only once.
* **FIFO Algorithm:** Strictly follows tax laws for Cost Basis.
* **PIT-38 Ready:** Generates a PDF report compatible with Polish tax forms.

## 📦 Installation

1.  **Clone:**
    ```bash
    git clone [https://github.com/your-repo/ibkr-tax-gemini.git](https://github.com/your-repo/ibkr-tax-gemini.git)
    cd ibkr-tax-gemini
    ```

2.  **Install:**
    ```bash
    pip install -r requirements.txt
    ```

    This installs the `sqlcipher3` driver required for encrypted database access.
    For development (tests, linting, formatting) install
    `pip install -r requirements-dev.txt` instead.

    Prefer not to install Python or Node at all? See [Docker](#docker-no-local-python-or-node).

3.  **Setup Security:**
    Create `.env`:
    ```ini
    SQLCIPHER_KEY=your_secret_key
    DATABASE_PATH=db/ibkr_history.db.enc
    ```

## 🧪 Try it with sample statements

No IBKR reports at hand? [`sample_statements/`](sample_statements/) holds
fictional Activity Statements for the last three years: a `Demo User` account
with 25 real instruments (dividend and growth stocks, equity and bond ETFs, in
USD and EUR), invented prices, 10–12 trades a month, dividends with withholding
tax and a stock split. Nothing in them comes from a real account.

```bash
cp sample_statements/*.csv data/
python main.py --import-data     # or, with Docker: make import
```

Then calculate a year or open the dashboard or portal as described below. Use
a separate `DATABASE_PATH` if this checkout already holds your own data, and
remove the sample files from `data/` before importing real statements. The
samples are produced by `tools/generate_sample_statements.py`; see
[sample_statements/README.md](sample_statements/README.md) to regenerate them.

## 🏃 Usage

The `main.py` script is now the single entry point for all operations.

```bash
# 1. Import Data
# Automatically scans the project 'data/' folder and adds only new records.
# Repeated imports are idempotent and report inserted/skipped counts.
# The import also downloads the NBP rates the transactions need and stores them
# in the database; later calculations do not ask NBP for completed months.
# Without network the import still succeeds and the rates are fetched later.
python main.py --import-data

# 2. Generate Report
# Calculates taxes for the specific year using FIFO and NBP rates.
python main.py --target-year 2024 --export-pdf --export-excel
```

### FIFO coverage preflight

Check whether imported history contains enough FIFO inventory for planned sales.
This is evidence for a preflight review only: it does not calculate tax, create a
sale, or persist any transaction.

```bash
python main.py --planned-sale AAPL:10:2024-12-31 --coverage-output json
python main.py --coverage-file planned-sales.json
```

Example `planned-sales.json`:

```json
[
  {"ticker": "AAPL", "quantity": 10, "as_of": "2024-12-31"},
  {"ticker": "MSFT", "quantity": "2.5", "as_of": "2024-12-31"},
  {"ticker": "TTE", "quantity": 4, "as_of": "2025-03-15"}
]
```

File rules:

- The file is a JSON array of objects with exactly the keys `ticker`,
  `quantity`, and `as_of`; any other key is rejected with an error.
- `ticker` contains only letters and digits, case-insensitive. Aliases are
  applied (`TOT` -> `TTE`, `FB` -> `META`).
- `quantity` is a positive number, written as a number or a string (a string
  keeps fractional quantities exact).
- `as_of` is a date in `YYYY-MM-DD` format.
- A ticker may appear only once. `--coverage-file` and `--planned-sale` can be
  combined; their items are merged and still must not repeat a ticker.

Each ticker is checked against its own history and the history of instruments
it came from through corporate actions (for example the old shares of a
merger), so a problem in an unrelated instrument does not block the check.

The report includes per-asset status, available and missing quantity, and FIFO
lot evidence. `NOT_COVERED` with `history_found: false` means no broker history
was imported for that asset; it is distinct from an imported history with zero
remaining holdings.

Calculations stop with a diagnostic if an NBP rate is unavailable or a sale
cannot be matched to inventory. Export failures are also reported as errors;
the application does not present incomplete tax totals as valid reports.

### Unmatched inventory and duplicate records

If a sale or corporate action removes more shares than the imported history
holds, the calculation (and a coverage check that needs that instrument) stops
with a message such as:

```text
CRITICAL ERROR [UNMATCHED_SELL]: Sell exceeds available inventory for XYZ (US0000000000) on 2022-04-01 by 15.0.
```

The next lines say what to do:

- **Duplicate records found.** Overlapping broker exports can describe the same
  event with different letter case or spacing (for example `59 FOR 500` and
  `59 for 500`), so it was imported twice. Back up the database file, then review
  and remove the duplicates:

  ```bash
  python tools/dedupe_transactions.py          # preview only, changes nothing
  python tools/dedupe_transactions.py --apply  # delete the duplicates
  ```

  The earliest stored record of each group is kept. New imports already skip
  such duplicates and count them as skipped.
- **No duplicate records found.** The history lacks the acquisitions before the
  reported date: import the broker statements that cover them.

### NBP rates in the database

The import stores the NBP rates the calculation needs in the encrypted
database, next to the transactions:

- Rates of every completed month that has a rate-bearing transaction (buy, sell,
  dividend, priced transfer in a non-PLN currency), plus the USD and EUR
  year-end rates shown on the dashboard, are downloaded once and reused by
  every later calculation. Archive years never require a new NBP request.
- The current month is not stored as final: NBP still publishes rates for it,
  so it is requested again in the next run.
- The T-1 rule and the rates themselves are unchanged; results are identical
  to downloading the rates from NBP.
- Without network the import still saves the transactions and prints
  `WARNING: NBP rates were not fully downloaded ...`; the next import or the
  calculation fetches the missing rates. No warning means all rates are stored.

**Upgrading an existing database.** Nothing has to be deleted or recreated. The
two new tables (`nbp_rate_months`, `nbp_rates`) are created automatically the
first time the updated application opens the database; `transactions` is not
changed. To fill the rates for all stored years, run once with network access:

```bash
python main.py --import-data
```

To check, calculate any past year without network access: it completes using
the stored rates. An older version of the application ignores the new tables,
so switching back is safe. If the database is lost, recreating it from the
reports with `--import-data` downloads the rates again.

### Stored results

Every import (`--import-data`, the portal's import, IB live and Web API sync)
also calculates every year that has transactions and stores the results in the
encrypted database (table `year_results`). The dashboard shows a stored result
immediately instead of recalculating it:

- A stored result is used only while the transactions that year's calculation
  reads (everything up to 31 December) and the calculation version are
  unchanged. New transactions in 2025 leave 2024 and earlier untouched; a
  corrected 2021 purchase recalculates 2021 and every later year. An
  application update that changes the calculation recalculates everything.
- A year that stops with a diagnostic (for example `UNMATCHED_SELL`) is stored
  with it, so the dashboard shows the error at once; the other years are still
  stored and the import succeeds. Temporary NBP errors are never stored.
- Excel and PDF files are no longer written during the calculation. **Open
  Excel** / **Open PDF** on the Dashboard creates the file from the current data
  and then opens it; an export failure is shown in the status line.
- The CLI (`python main.py --target-year ...`) still calculates directly and
  writes the reports requested with `--export-excel` / `--export-pdf`.

**Upgrading an existing database.** The `year_results` table is created
automatically. Run `python main.py --import-data` once (or start the portal,
which imports on start) to store the results of all years; until then a year is
calculated and stored the first time it is opened. Older application versions
ignore the table.

### Desktop GUI

Install Python dependencies, then start the Electron dashboard:

```bash
cd gui
npm install
npm start
```

The GUI starts a local backend on `127.0.0.1:8000`, waits for its `/health`
endpoint, and uses the same encrypted database and report output as the CLI.
It works in a single window: clicking a ticker shows its page in place, with
the top bar still available; **← Back**, the **Tax Architect** link or `Esc`
returns to the previous view. The ☀/☾ toggle in the top bar switches between
the light (default) and dark theme; the choice is remembered.

### Web portal (browser)

The same tabbed portal, with the same light/dark switch, also runs in a normal browser, without Electron.
It needs only Python and the `.env` from the installation steps.

1.  Start the backend (keep this terminal open):
    ```bash
    python gui/backend/api.py
    ```
    It listens on `http://127.0.0.1:8000` and must be started from the project
    root so it finds `.env` and the encrypted database.

2.  Open **http://127.0.0.1:8000/** in a browser. The backend serves the portal
    itself. On start the portal loads the available years and shows the stored
    results of the latest one, so the Dashboard fills in without any clicks and
    without recalculating. It then imports the statement files from `data/` in
    the background; only if that adds records does it refresh the Dashboard. If it shows "Backend is unavailable", check
    that the backend is running. (Opening `gui/ui/index.html` directly from
    disk also works.)

3.  To look at another year, choose it in the top bar: its results load at once
    and the current view stays open (errors switch to the Workspace view).
    The **currency** selector next to it shows amounts in PLN, USD or EUR at
    the NBP rate of the year's last day (display only; reports stay in PLN).
    The **Tickers** tile counts the tickers with sales or dividends in the year.
    Hover a slice of the Dashboard chart to see which ticker it is (the grey
    slice groups the rest). When the ticker table has more rows, a **↓ N more**
    button at its bottom scrolls it down, and once scrolled, a **↑ N above** button at its top
    scrolls it back up. Click any ticker to open its sales, dividends and open lots
    in a new tab (in the desktop GUI: in the same window),
    or hover it for a short summary.

Stop the backend with `Ctrl+C`. The backend only accepts requests from
`file://` pages and `localhost`/`127.0.0.1`, so it is not reachable from other
machines.

| View | What it shows |
|------|---------------|
| Dashboard | P&L and dividend totals, per-ticker breakdown, buttons that create and open the Excel/PDF reports |
| Reports → Dividends | Every dividend payment of the year with filter, sorting and totals |
| Reports → Analytics | Per-ticker realized P&L, dividends and total result |
| Reports → Portfolio | Open FIFO lots per ticker: cost basis, original-currency cost, and market value / unrealized P&L from current Yahoo Finance quotes (shown as `-` when no quote exists; needs internet) |
| Workspace | Calculation progress, CSV import, IB connections, FIFO coverage check |

The Dividends, Analytics and Portfolio views show the most recently calculated
year and stay empty until a calculation succeeds.

### Docker (no local Python or Node)

The browser portal and the CLI also run in a local Docker image, so nothing
is installed into your Python or Node setup. You need Docker with Compose v2;
`make` is optional (every target below is a plain `docker compose` command).

1.  Put your statements in `data/` and create `.env` with your key:
    ```ini
    SQLCIPHER_KEY=your_secret_key
    ```
2.  Build the image and start the portal:
    ```bash
    make build
    make up        # then open http://127.0.0.1:8000/
    ```

| Make target | Same without `make` | What it does |
|---|---|---|
| `make build` | `docker compose build` | Build the image |
| `make up` | `docker compose up -d` | Start the portal at `http://127.0.0.1:8000/` |
| `make down` | `docker compose down` | Stop the portal |
| `make logs` | `docker compose logs -f` | Follow the portal logs |
| `make import` | `docker compose run --rm app python main.py --import-data` | Import the CSV statements from `data/` |
| `make report YEAR=2025` | `docker compose run --rm app python main.py --target-year 2025 --export-excel --export-pdf` | Write the Excel and PDF reports to `output/` |
| `make coverage SALE=AAPL:10:2025-12-31` | `docker compose run --rm app python main.py --planned-sale AAPL:10:2025-12-31` | FIFO coverage check for one planned sale |
| `make coverage SALES=sales.json` | `docker compose run --rm -v "$PWD/sales.json:/tmp/planned_sales.json:ro" app python main.py --coverage-file /tmp/planned_sales.json` | FIFO coverage check for a JSON file |
| `make dedupe` | `docker compose run --rm app python tools/dedupe_transactions.py` | List duplicate records |
| `make dedupe-apply` | `docker compose run --rm app python tools/dedupe_transactions.py --apply` | Delete those duplicates |
| `make shell` | `docker compose run --rm app bash` | Shell in the container |
| `make demo` | `cd gui && npm run demo` | Record `docs/demo.gif` from the sample statements (needs Docker, ffmpeg and Node; run it before merging UI changes) |

How it works and what to know:

- **Your data stays on your machine, outside the image.** `data/` (read-only),
  `db/` and `output/` are mounted from the project folder, and `.env` is
  passed at start. The build only sees the code (`.dockerignore` is an
  allow-list), so no statement, database or key ends up in the image.
- **Existing database.** The image uses SQLCipher 4, like a local installation,
  so your current `db/ibkr_history.db.enc` opens with the same key. A database
  with another file name: set `DB_FILE=name.db.enc`. `DATABASE_PATH` from
  `.env` is not used in the container; the database is always in `db/`.
- **Other folders or port:** `DATA_DIR`, `DB_DIR`, `OUTPUT_DIR` and `PORT`
  (shell variables or entries in `.env`). The folders must exist before the
  container starts; `make` creates them (set as shell variables), without
  `make` run `mkdir -p data db output` first.
- **Local access only.** The portal is published on `127.0.0.1` and cannot be
  reached from other machines. The process in the container does not run as
  root; on Linux `make` runs it with your user ID, so reports belong to you
  (without `make`, set `APP_UID` and `APP_GID`).
- **Limits.** No Electron: use the portal in your browser. Reports are
  downloaded by the browser (**Download Excel** / **Download PDF**). Only CSV
  statement import is available: the IB live and IB Web API integrations are
  switched off in the container.
- **Colima / Docker Desktop on macOS** share your home folder with Docker by
  default; keep the project there.

### IB Live API (optional)

CSV import from `data/` remains the default and required workflow. A
read-only live connection to Interactive Brokers TWS/IB Gateway is available
as an **opt-in** alternative/supplement for pulling recent executed trades
directly from a running Gateway session.

**Setup requirements:**

1. Install and run **IB Gateway** (recommended) or TWS, and log in to a
   **paper trading** account (recommended for testing) or live account.
2. In IB Gateway/TWS, enable API access: *Configure → Settings → API →
   Enable ActiveX and Socket Clients*, and add `127.0.0.1` to trusted IPs.
3. Note the socket port shown in the API settings. Defaults used by this
   project: `4002` (paper Gateway), `4001` (live Gateway), `7497` (paper
   TWS), `7496` (live TWS).
4. Add to your `.env` to opt in (live sync is disabled unless set):
   ```ini
   IB_LIVE_ENABLED=True
   IB_HOST=127.0.0.1
   IB_PORT=4002
   IB_CLIENT_ID=1
   ```
   Each concurrent connection to the same Gateway must use a distinct
   `IB_CLIENT_ID`.
5. In the desktop GUI, use **Check IB Connection** to verify connectivity
   and **Live Sync** to pull and store new executions. Both actions report
   success/failure in place; neither blocks CSV import if Gateway is down.

**Operational limits of read-only access:**

* Only executed trades (fills), positions, account summary, and open orders
  are requested. The connector never places, modifies, or cancels orders.
* Dividends, withholding taxes, and corporate actions are **not** available
  through this live path; they still require CSV/Flex Query import.
* Fills reflect executions visible to the current API session. For full
  historical trade history, use CSV import instead.
* If IB Gateway/TWS is not running, not configured, or the session is lost,
  the live sync reports a clear error and CSV import continues to work
  unaffected.

### IB Web API via Client Portal Gateway (optional)

The Client Portal Web API is a separate, HTTPS-based alternative to the
socket connector above. It is disabled by default and requires a locally
running **Client Portal Gateway (CPGW)** with a manually authenticated IBKR
browser session.

**Setup requirements:**

1. Download and unpack the Client Portal Gateway from Interactive Brokers.
   Install a supported Java runtime if the Gateway does not include one.
2. Start CPGW using its bundled launch script and configuration. Its default
   local URL is `https://localhost:5000`.
3. Open that URL in a browser, log in with IBKR credentials, and complete 2FA.
   The application does not handle credentials, start CPGW, or automate 2FA.
4. Add the following to `.env` to opt in:
   ```ini
   IB_WEB_API_ENABLED=True
   IB_WEB_BASE_URL=https://localhost:5000/v1/api
   IB_WEB_VERIFY_SSL=False
   IB_WEB_REQUEST_TIMEOUT=10
   ```
   CPGW uses a local self-signed certificate by default. Keep
   `IB_WEB_VERIFY_SSL=False` only for that local default; set it to `True`
   when CPGW is configured with a trusted certificate.
5. In the desktop GUI, use **Check CPGW Connection** to inspect the browser
   session, then **Web API Sync** to import the available recent executions.
   A "log in via the browser" message means CPGW needs a fresh manual login.

**Operational limits of read-only access:**

* The connector requests account data, open positions, and recent trade
  confirmations only. It never creates, modifies, or cancels orders.
* The Web API trade endpoint is not a complete historical statement. Use the
  CSV/Flex Query import for historical executions, dividends, withholding tax,
  and corporate actions.
* CPGW sessions expire and must be kept alive; a later expiry requires another
  browser login with 2FA. Permission and rate-limit responses are reported as
  actionable sync errors.
* The Web API connector, the TWS/Gateway connector, and CSV import are
  independent. A failure in one does not block either of the others.

## 📱 Mobile apps (Android and iOS)

**Portfolio Companion** is an informational portfolio viewer for the phone: it imports IBKR Activity Statements (CSV) on the device and shows holdings, returns, dividends and activity. It does not calculate PIT-38. The Android and iOS apps, their build instructions, user guide and privacy notice live in a separate, **private** repository, [broker-companion](https://github.com/Shearwater1978/broker-companion); the link works only for accounts that have been given access.

This repository stays the core project: the report parser, FIFO, NBP rates, PIT-38 and the desktop and web tools. The mobile parsers and FIFO are ports of the Python reference here and are kept equal to it through shared synthetic parity fixtures. This repository owns them and their generator (`tests/fixtures/parity`, `tools/generate_parity_fixtures.py`, see [its README](tests/fixtures/parity/README.md)); broker-companion keeps byte-identical copies.

## 🛡️ Supply-chain security

These checks run on free GitHub Actions; none needs an account or a key.

* **OpenSSF Scorecard** (`.github/workflows/scorecard.yml`): on push to `main` and weekly. The score is
  public (badge above); the findings appear under **Security → Code scanning**.
* **CodeQL** for Python, JavaScript and the workflows themselves (`.github/workflows/codeql.yml`):
  on pull requests, on push to `main` and weekly.
* **Bandit**, **pip-audit** and a lock check (`.github/workflows/security.yml`): on pull requests
  and weekly. pip-audit looks up every package in `requirements-lock.txt` in the PyPI vulnerability
  database; the lock check fails when the lock no longer matches `requirements.txt`.
* **Dependabot** (`.github/dependabot.yml`): weekly updates for pip, npm, GitHub Actions and the
  Docker base image. Actions are pinned by commit SHA; Dependabot moves the pins.
* **pre-commit** (`.pre-commit-config.yaml`): besides black and flake8, runs Bandit, gitleaks (secrets),
  a private-key check and, when a `requirements*.txt` file changes, pip-audit.
* **Test guards** (`tests/test_security_guards.py`, `tests/conftest.py`): no plaintext `sqlite3` in
  app code, outbound hosts only from an allow-list and only over HTTPS, and no network access from
  tests.

To report a vulnerability, see [SECURITY.md](SECURITY.md).

### Pinned dependencies

`requirements.txt` lists what the app needs, without exact versions, and stays the file to install
from on Windows and macOS. `requirements-lock.txt` is generated from it: it pins every package,
including indirect ones, to one version and records the SHA-256 hash of each allowed file. The Docker
image installs only from the lock with `pip --require-hashes`, so a package that was swapped or
re-uploaded on PyPI fails the build instead of being installed. pip-audit checks the same lock.

CI installs its tools the same way: `requirements-dev-lock.txt` (from `requirements-dev.txt`: the
app plus test, lint and format tools) and `requirements-ci-lock.txt` (from `requirements-ci.txt`:
Bandit, pip-audit, pip-tools). No workflow runs `pip install` without `--require-hashes`; a test
(`tests/test_security_guards.py`) keeps it that way.

After changing any of the three requirements files, regenerate the locks **with Python 3.12**, the
version CI and the Docker image use (another version can resolve different packages, and the `lock`
check then fails):

```bash
python3.12 -m venv .venv-lock
.venv-lock/bin/pip install --require-hashes -r requirements-ci-lock.txt
.venv-lock/bin/python tools/update_locks.py
```

Commit each requirements file together with its lock. The locks are resolved for Python 3.12 on
Linux; to install from one locally, use the same Python 3.12, for example
`pip install --require-hashes -r requirements-lock.txt`.

### Recommended repository settings

For forks and maintainers, under **Settings**:

* **Rules → Rulesets** for `main`: require a pull request; block force pushes and deletion; require
  the status checks `build`, `bandit`, `docker` and `Analyze (python)`, with branches up to date
  before merging; require conversation resolution.
* **Code security**: enable Dependabot alerts and security updates, secret scanning with push
  protection, and private vulnerability reporting. Leave CodeQL "default setup" off; the workflow
  above replaces it.
* **Actions → General**: workflow permissions "Read repository contents"; do not allow Actions to
  approve pull requests.

### Verify a release

Each GitHub release carries, as assets, the source archive `ibkr-tax-gemini-<version>.tar.gz`, its
SBOM (`.spdx.json`), the signed provenance bundle (`.intoto.jsonl`), and `SHA256SUMS`. The workflow
`.github/workflows/release.yml` builds them on a GitHub-hosted runner and signs a build-provenance
attestation for the archive and the SBOM with Sigstore. No key is involved: the signature is tied to
the workflow's identity, and it is recorded in the public Sigstore transparency log.

The SBOM (SPDX 2.3, made by [Syft](https://github.com/anchore/syft)) lists what the app needs to
run: every Python package pinned in `requirements-lock.txt`, and Electron with its dependencies from
`gui/package-lock.json` for the desktop dashboard. It leaves out the test, lint and CI tools
(`requirements-dev-lock.txt`, `requirements-ci-lock.txt`). The SBOM of release 3.0.0 predates the lock
file and lists no Python packages.

Download the assets of a release and check them. This needs a recent [GitHub CLI](https://cli.github.com/):
older versions (for example 2.54) fail with `unsupported tlog public key type`, because they do not
know the current Sigstore keys; update `gh` and run the check again.

```bash
gh release download v3.1.0 --repo Shearwater1978/ibkr-tax-gemini --dir release-check
cd release-check

# The files are the ones the workflow produced (nothing corrupted or replaced).
sha256sum -c SHA256SUMS --ignore-missing      # macOS: shasum -a 256 -c SHA256SUMS --ignore-missing

# The archive was built from this repository by its release workflow.
gh attestation verify ibkr-tax-gemini-3.1.0.tar.gz --repo Shearwater1978/ibkr-tax-gemini
```

For a stricter check, add
`--signer-workflow Shearwater1978/ibkr-tax-gemini/.github/workflows/release.yml`: verification then
fails for a file signed by any other workflow of this repository.

To check against the bundle from the release instead of fetching the attestation from GitHub, add
`--bundle ibkr-tax-gemini-3.1.0.intoto.jsonl`.

A successful `gh attestation verify` may print nothing; exit code 0 means the check passed. Add
`--format json` to see what was verified.

A passing `gh attestation verify` proves that the archive was built **from this repository by this
workflow** and has not changed since. It does not prove that
the code is free of bugs or vulnerabilities, and the checksums alone prove only that the files match
`SHA256SUMS`, which comes from the same release.

The attestation names the commit the workflow ran from. For a release built when it was published,
that is the release tag's commit. When the workflow is run by hand for an existing tag (as was done
for release 3.0.0), it names the commit on `main` that the workflow ran from, and the archive is built
from the tag given as input.

## ⚠️ Disclaimer
Educational purpose only. Not financial advice.
