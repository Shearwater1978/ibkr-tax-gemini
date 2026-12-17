# Calculation Reliability Specification

## Purpose

Ensure tax calculations and generated reports fail visibly when required exchange rates, inventory matches, or output writes are unavailable, so users never receive silently incorrect totals.

## Requirements

### Requirement: Explicit exchange-rate failures

The calculation MUST NOT substitute rate `1.0` for a missing NBP rate when a non-PLN monetary value must be converted. It MUST either stop the calculation or return a result explicitly marked incomplete with the affected date and currency. A rate is not required for a non-cash corporate action that changes share quantity but has zero price and zero fee.

#### Scenario: NBP unavailable

- **WHEN** a rate-bearing non-PLN transaction has no usable NBP rate
- **THEN** the calculation is rejected or marked incomplete and identifies the missing rate; it MUST NOT present a normal tax total

#### Scenario: Zero-value non-cash corporate action

- **WHEN** a non-PLN corporate action changes share quantity and has zero price and zero fee
- **THEN** the calculation does not require an NBP rate for that event and MUST NOT use a fallback rate to convert a monetary value

### Requirement: Unmatched sell diagnostics

The FIFO calculation MUST detect and expose any sell quantity that cannot be matched to inventory, and a normal report MUST NOT silently include revenue for an unmatched quantity.

#### Scenario: Sell exceeds inventory

- **WHEN** inventory contains fewer shares than a SELL event requests
- **THEN** the calculation returns a blocking diagnostic containing ticker, date, and unmatched quantity

### Requirement: Report completeness

CLI, Excel, and PDF outputs MUST distinguish a successfully generated report from a report with calculation or export errors.

#### Scenario: Export failure

- **WHEN** calculation succeeds but an exporter cannot write its output
- **THEN** the operation reports an export error and MUST NOT claim that report as successfully generated

### Requirement: Actionable unmatched-inventory errors

When a calculation or FIFO coverage check stops because a sell or corporate-action removal exceeds available inventory, the CLI MUST print the diagnostic code and message without a Python traceback and exit with a non-zero status. It MUST also print the next step: if the loaded history contains case-variant duplicate records, it MUST name the duplicate cleanup command; otherwise it MUST state that acquisition history before the reported date is missing and should be imported.

#### Scenario: Duplicated corporate action

- **WHEN** the database holds a merger removal twice with descriptions that differ only in letter case and the user runs the tax calculation
- **THEN** the CLI prints `UNMATCHED_SELL` with ticker, ISIN, date and quantity, reports the number of duplicate records found, and names the cleanup command to preview and apply

#### Scenario: Missing purchase history

- **WHEN** a sell exceeds inventory and the history contains no case-variant duplicates
- **THEN** the CLI prints the diagnostic and advises importing broker history that covers the acquisitions before the reported date

### Requirement: Persistent exchange rates

NBP rates of completed months MUST be stored in the encrypted database once downloaded and MUST be read from it by later calculations instead of requesting NBP again. Rates of the current month MUST NOT be treated as final. Stored rates MUST produce exactly the same calculation results as rates downloaded from NBP, and the T-1 rule MUST stay unchanged.

#### Scenario: Calculation after import

- **WHEN** an import has stored the rates for all transactions and the user calculates a year without network access
- **THEN** the calculation completes with stored rates and makes no NBP request

#### Scenario: Same results

- **WHEN** the same year is calculated once with rates downloaded from NBP and once with stored rates
- **THEN** both results are identical

#### Scenario: Current month

- **WHEN** a transaction falls in the current month
- **THEN** its month's rates are not stored as final and are requested again in a later run

### Requirement: Rate download during import

After saving imported records, the import MUST download and store the NBP rates that the stored transactions and the year-end reference rates require. If NBP is unreachable, the import MUST still succeed, report a warning, and stop requesting further rates; the calculation then requests the missing rates.

#### Scenario: Offline import

- **WHEN** the user imports statements without network access
- **THEN** the records are saved, a warning says the rates were not fully downloaded, and the import does not wait for one timeout per month
