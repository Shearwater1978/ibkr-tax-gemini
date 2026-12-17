# Spec Delta

## ADDED Requirements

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
