# fifo-coverage-check Specification

## Purpose

Provide a non-destructive preflight check that confirms whether imported broker history contains enough asset quantity and FIFO lot evidence to support a planned sale before the user relies on the result for a tax return.

## Requirements

### Requirement: Planned sale input

The coverage check MUST accept one or more planned sale items, each containing a ticker, a positive quantity, and an as-of date. Price, commission, currency conversion, and tax amount MUST be optional or ignored by this operation.

#### Scenario: Multiple planned assets

- **WHEN** the user submits planned sales for multiple tickers
- **THEN** the operation evaluates every item independently and returns one result per ticker

### Requirement: FIFO quantity coverage

The coverage check MUST reconstruct available quantity as of the requested date using chronological transaction ordering and applicable corporate actions, then compare it with the requested quantity without persisting a sale.

#### Scenario: Fully covered sale

- **WHEN** imported history contains at least the requested quantity for a ticker as of the planned sale date
- **THEN** the result status is `COVERED` and includes requested and available quantities

#### Scenario: Missing acquisition history

- **WHEN** imported history contains less than the requested quantity for a ticker
- **THEN** the result status is `PARTIAL` or `NOT_COVERED`, includes the missing quantity, and identifies that additional broker history is required

### Requirement: FIFO lot evidence

A covered or partially covered result MUST include the acquisition lots consumed in FIFO order, including ticker, acquisition date, quantity contribution, and source record identity when available.

#### Scenario: Lot trace

- **WHEN** a planned sale is covered by multiple historical lots
- **THEN** the result lists the lots in oldest-first order and their quantities sum to the covered quantity

### Requirement: Non-destructive operation

The coverage check MUST NOT insert, update, delete, or persist a `SELL` transaction and MUST NOT alter the inventory used by a subsequent tax calculation.

#### Scenario: Check followed by calculation

- **WHEN** the user runs a coverage check and then runs the normal tax calculation
- **THEN** the calculation sees the same database records and inventory it would have seen without the check

### Requirement: Report output

The operation MUST produce human-readable report output and machine-readable results containing an overall status, per-asset status, requested quantity, available quantity, missing quantity, as-of date, and evidence lots.

#### Scenario: Mixed result report

- **WHEN** one planned asset is covered and another is not covered
- **THEN** the report shows both per-asset outcomes and an overall incomplete status

### Requirement: Instrument isolation

The coverage result for a ticker MUST depend only on the history of that ticker and of instruments linked to it through corporate actions recorded on the same date with the same corporate-action description (for example the old shares of a merger). Inconsistent history of an unrelated instrument MUST NOT prevent or change the result for the requested ticker. Shares received in a corporate action MUST keep the acquisition dates of the shares they replaced, as in the normal calculation.

#### Scenario: Broken unrelated instrument

- **WHEN** the history of one instrument removes more shares than were acquired and the user checks coverage for a different ticker
- **THEN** the check returns the coverage result for the requested ticker

#### Scenario: Shares received in a merger

- **WHEN** the requested ticker was received in exchange for another instrument's shares
- **THEN** the evidence lots carry the acquisition dates of the original shares

### Requirement: Planned sales file

The coverage check MUST accept a JSON file containing an array of objects, each with exactly the keys `ticker`, `quantity` and `as_of`. Items from the file and from command-line arguments MUST be combined. A file that is not an array of such objects MUST be rejected with an error message naming the problem, without a traceback.

#### Scenario: Unexpected key

- **WHEN** a planned-sales file item contains a key other than `ticker`, `quantity` or `as_of`
- **THEN** the CLI prints a coverage error naming the unexpected key and exits with a non-zero status

### Requirement: Coverage calculation errors

When reconstructing inventory fails with a calculation diagnostic, the CLI MUST print the diagnostic and next-step hint without a traceback, and the GUI API MUST respond with status 422 and the diagnostic fields instead of reporting the database as unavailable.

#### Scenario: Unmatched inventory in requested instrument

- **WHEN** the requested ticker's own history removes more shares than were acquired
- **THEN** the CLI prints `UNMATCHED_SELL` with a next-step hint, and the GUI API responds 422 with code `UNMATCHED_SELL`
