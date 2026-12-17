# Spec Delta

## ADDED Requirements

### Requirement: Actionable unmatched-inventory errors

When a calculation or FIFO coverage check stops because a sell or corporate-action removal exceeds available inventory, the CLI MUST print the diagnostic code and message without a Python traceback and exit with a non-zero status. It MUST also print the next step: if the loaded history contains case-variant duplicate records, it MUST name the duplicate cleanup command; otherwise it MUST state that acquisition history before the reported date is missing and should be imported.

#### Scenario: Duplicated corporate action

- **WHEN** the database holds a merger removal twice with descriptions that differ only in letter case and the user runs the tax calculation
- **THEN** the CLI prints `UNMATCHED_SELL` with ticker, ISIN, date and quantity, reports the number of duplicate records found, and names the cleanup command to preview and apply

#### Scenario: Missing purchase history

- **WHEN** a sell exceeds inventory and the history contains no case-variant duplicates
- **THEN** the CLI prints the diagnostic and advises importing broker history that covers the acquisitions before the reported date
