# Spec Delta

## MODIFIED Requirements

### Requirement: Calculation workflow

The dashboard MUST load the results of the selected year as soon as the year is selected, one year at a time, show progress state while loading, and display realized P&L, gross dividends, and open positions after success.

#### Scenario: Successful calculation

- **WHEN** the user selects a year
- **THEN** the year selector is disabled while loading and the returned summary is displayed when the results are ready
