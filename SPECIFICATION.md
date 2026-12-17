# Technical Specification: IBKR Tax Assistant (v2.2.0)

## 1. System Architecture
Modular architecture separating Data Ingestion, Encryption, Logic, and Reporting.

```text
[IBKR CSV] -> [Universal Parser] -> [SQLCipher DB] -> [FIFO Core] -> [Reporters]
```

## 2. Key Modules (v2.2.0)

### 2.1. Security (`src/db_connector.py`)
* **SQLCipher:** AES-256 encryption at rest.
* **Decoupled Key:** Managed via `.env`.

### 2.2. Ingestion (`src/parser.py`)
* **Dynamic Mapping:** Adapts to Activity Statements and Flex Queries.
* **Normalization:** Unifies date formats (`MM/DD/YYYY` -> ISO).
* **Sanitization:** Filters metadata and total rows.
* **Deduplication:** Skips records whose `SourceKey` already exists, and trade or corporate-action records that differ from a stored one only by letter case or spacing in the description (`src/duplicates.py`). Stored duplicates of that kind are removed explicitly with `tools/dedupe_transactions.py --apply`.

### 2.3. FX Engine (`src/nbp.py`)
* **Algorithm:** Smart Batch Caching. Fetches monthly chunks to minimize API calls (12 calls/year).
* **Persistence (`src/rate_store.py`):** completed months are stored in the encrypted DB (`nbp_rate_months`, `nbp_rates`, rates as exact text) and downloaded during import; the current month is never treated as final.
* **Compliance:** Implements strict T-1 (business day lookback) rule.

### 2.4. Core Logic
* **FIFO:** Queue-based matching (First-In-First-Out).
* **Tax Linking:** Associates Withholding Tax records with Dividends.
* **Stored results (`src/year_results.py`):** every import calculates all years and stores them in `year_results` with a fingerprint of the transactions up to 31 December and `CALCULATION_VERSION`; the GUI API reuses a result only while the fingerprint matches. Bump `CALCULATION_VERSION` whenever a code change can alter results for unchanged data.

### 2.5. Deployment
* **Local:** CLI (`main.py`), desktop app (Electron, `gui/`) or browser portal served by `gui/backend/api.py`.
* **UI theme:** the desktop app and the portal share `gui/ui/index.html`, which has a light (default) and a dark theme. Every color is a CSS variable of `:root` (light) or `:root[data-theme="dark"]`; the top-bar switch stores the choice in `localStorage` (`taxTheme`), and a script in `<head>` applies it before the first paint. Reports are not themed.
* **Docker (`Dockerfile`, `compose.yaml`, `Makefile`):** portal and CLI in a local image (Python 3.12, SQLCipher 4, non-root). `data/` (read-only), `db/` and `output/` are mounted, `.env` is passed at run time, and `.dockerignore` is an allow-list of code. The container sets `API_HOST=0.0.0.0` (published on host `127.0.0.1` only), `REPORT_DELIVERY=download` and `IB_INTEGRATIONS=false`.

## 3. Database Schema
Single source of truth: `transactions` table (TradeId, Date, EventType, Ticker, Quantity, Price, Amount, Fee).