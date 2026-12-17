# Spec Delta

## MODIFIED Requirements

### Requirement: Report availability

The calculation endpoint MUST report independently whether an Excel and a PDF report can be produced for the year, without writing either file. Opening a report MUST generate that file from the current data and then open it; if generation fails, the open request MUST return an error and MUST NOT open or claim an existing file.

#### Scenario: PDF generator not installed

- **WHEN** the PDF dependency is unavailable
- **THEN** the calculation response marks PDF unavailable and Excel available

#### Scenario: One export fails

- **WHEN** the user opens the Excel report and the file cannot be written
- **THEN** the open request returns an error, no file is opened, and opening the PDF report is unaffected

## ADDED Requirements

### Requirement: Calculation from stored results

The calculation endpoint MUST return the stored result of the year when it is valid, and otherwise calculate, store and return it. The response fields MUST be the same in both cases; year-end FX rates and broker NAV MUST be read on each request. A stored blocking diagnostic MUST be returned as the same 422 error a fresh calculation produces.

#### Scenario: Unchanged data

- **WHEN** the dashboard requests a year whose stored result is valid
- **THEN** the endpoint returns it without running FIFO

#### Scenario: Stored diagnostic

- **WHEN** the stored result of a year holds `UNMATCHED_SELL`
- **THEN** the endpoint responds 422 with that diagnostic
