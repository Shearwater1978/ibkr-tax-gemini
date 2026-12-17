# GUI API Specification

## Purpose

Provide a stable local HTTP contract that lets the desktop dashboard import transactions, calculate tax reports, surface diagnostics, and open generated files without duplicating calculation logic.

## Requirements

### Requirement: Year discovery

The local API MUST return available transaction years in descending order and MUST return an empty list when the database contains no dated transactions.

#### Scenario: Years are available

- **WHEN** the client requests available years
- **THEN** the API returns a successful response containing unique years sorted newest first

### Requirement: Import result

The import endpoint MUST execute the atomic import workflow and MUST report inserted and skipped duplicate counts.

#### Scenario: Repeated import

- **WHEN** the client imports the same source data twice
- **THEN** the first response reports inserted records and the second reports zero new records with skipped duplicates

### Requirement: Calculation diagnostics

The calculation endpoint MUST preserve calculation diagnostics as structured error responses and MUST return 404 when no transactions exist through the requested year.

#### Scenario: Missing year data

- **WHEN** the client requests a year with no available transactions
- **THEN** the API returns HTTP 404 with a stable error body

#### Scenario: Unreliable calculation

- **WHEN** NBP rates are unavailable or FIFO reports an unmatched quantity
- **THEN** the API returns a non-success response containing the diagnostic code and relevant date, ticker, currency, or quantity

### Requirement: Report availability

The calculation endpoint MUST report independently whether an Excel and a PDF report can be produced for the year, without writing either file. Opening or downloading a report MUST generate that file from the current data first; if generation fails, the request MUST return an error and MUST NOT open, return, or claim an existing file.

#### Scenario: PDF generator not installed

- **WHEN** the PDF dependency is unavailable
- **THEN** the calculation response marks PDF unavailable and Excel available

#### Scenario: One export fails

- **WHEN** the user opens the Excel report and the file cannot be written
- **THEN** the open request returns an error, no file is opened, and opening the PDF report is unaffected

#### Scenario: Download a report

- **WHEN** the client requests the download of a year's Excel or PDF report
- **THEN** the report is generated and returned as a file attachment

### Requirement: Safe report opening

Report-opening endpoints MUST accept only generated files for the requested year and MUST return 404 when the file does not exist.

#### Scenario: Missing report

- **WHEN** the client requests an output file that has not been generated
- **THEN** the API returns HTTP 404 without attempting to open an arbitrary path

### Requirement: Per-ticker calculation summary

A successful calculation response MUST include a per-ticker summary list, sorted by ticker, where each entry contains the ticker, the sum of realized profit or loss in PLN, the sum of gross dividends in PLN for the requested year, and the number of realized sales. Tickers having only dividends or only sales MUST still be included, and existing response fields MUST remain unchanged.

#### Scenario: Ticker with dividends only

- **WHEN** a ticker has dividends but no realized sales in the requested year
- **THEN** the summary contains that ticker with zero profit and zero sales

#### Scenario: Backward compatibility

- **WHEN** a client ignores the per-ticker summary
- **THEN** all previously documented response fields are present with unchanged meaning

### Requirement: Dividend payment details

A successful calculation response MUST include a list of the dividend payments of the requested year, each with ex-date, ticker, currency, exchange rate, gross amount in PLN, and tax withheld in PLN. Existing response fields MUST remain unchanged, and the list MUST be empty when there are no dividends.

#### Scenario: Dividends present

- **WHEN** the requested year contains dividends
- **THEN** each payment appears once with its gross and withheld amounts

#### Scenario: No dividends

- **WHEN** the requested year contains no dividends
- **THEN** the list is present and empty

### Requirement: Open lot details

A successful calculation response MUST include a list of the open lots at the end of the requested year, each with ticker, buy date, quantity, cost per share in the original currency, total cost in PLN, and currency. Existing response fields MUST remain unchanged, and the list MUST be empty when there are no open lots.

#### Scenario: Open lots present

- **WHEN** the requested year ends with open positions
- **THEN** each open lot appears once and the list length equals the reported open positions count

#### Scenario: No open lots

- **WHEN** there are no open positions
- **THEN** the list is present and empty

### Requirement: Display exchange rates

A successful calculation response MUST include display exchange rates: the NBP rate date and the PLN value of one USD and one EUR on that date, where the date is the last day of the requested year or the current date for a year still in progress. A currency whose rate cannot be obtained MUST be omitted without failing the calculation, and existing response fields MUST remain unchanged.

#### Scenario: Rates present

- **WHEN** a calculation succeeds for a completed year
- **THEN** the response contains the rate date and USD and EUR rates

#### Scenario: Rate unavailable

- **WHEN** NBP has no rate for EUR
- **THEN** the response omits EUR, still succeeds, and keeps the USD rate

### Requirement: Sale details

A successful calculation response MUST include a list of the realized sales of the requested year, each with ticker, sale date, quantity, sale price, currency, sale amount in PLN, cost basis in PLN, and profit or loss in PLN. Existing response fields MUST remain unchanged, and the list MUST be empty when there are no sales.

#### Scenario: Sales present

- **WHEN** the requested year contains sales
- **THEN** each sale appears once and the per-ticker profit equals the sum of its sales' profit

#### Scenario: No sales

- **WHEN** the requested year contains no sales
- **THEN** the list is present and empty

### Requirement: Calculation from stored results

The calculation endpoint MUST return the stored result of the year when it is valid, and otherwise calculate, store and return it. The response fields MUST be the same in both cases; year-end FX rates and broker NAV MUST be read on each request. A stored blocking diagnostic MUST be returned as the same 422 error a fresh calculation produces.

#### Scenario: Unchanged data

- **WHEN** the dashboard requests a year whose stored result is valid
- **THEN** the endpoint returns it without running FIFO

#### Scenario: Stored diagnostic

- **WHEN** the stored result of a year holds `UNMATCHED_SELL`
- **THEN** the endpoint responds 422 with that diagnostic

### Requirement: Backend run settings

The backend MUST read its listen address, the report delivery mode (`open` or `download`), and whether IB integrations are enabled from its configuration, defaulting to the loopback address, `open`, and enabled. The health endpoint MUST report the delivery mode and whether IB integrations are enabled.

#### Scenario: Default settings

- **WHEN** none of these settings is configured
- **THEN** the backend listens on the loopback address, opens reports with the desktop program, and allows IB integrations

#### Scenario: Open request in download mode

- **WHEN** the delivery mode is `download` and the client asks to open a report
- **THEN** the API returns HTTP 409 and starts no desktop program

#### Scenario: IB integrations disabled

- **WHEN** IB integrations are disabled and the client calls an IB status or sync endpoint
- **THEN** the API returns HTTP 403 and makes no connection
