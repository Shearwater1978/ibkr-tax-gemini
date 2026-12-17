# Spec Delta

## MODIFIED Requirements

### Requirement: Automatic data loading on start

When the portal starts and the backend is ready, it MUST load the available years, select the latest year and show its results without any user action, showing the Dashboard when finished; it MUST then import the statement files. When that import adds records, the portal MUST reload the years and show the refreshed results. A failed import MUST NOT prevent showing already stored data. When no years are available, the portal MUST NOT calculate and MUST leave manual import available; if the start-up import then adds records, the portal MUST show the latest year.

#### Scenario: Start with data

- **WHEN** the portal starts with stored data
- **THEN** the Dashboard shows results for the latest year without waiting for the import

#### Scenario: Import adds records

- **WHEN** the start-up import adds records
- **THEN** the years are reloaded and the Dashboard shows the recalculated latest year

#### Scenario: Import fails

- **WHEN** the automatic import fails but years exist in storage
- **THEN** the latest year is still shown and the import error is visible in the Workspace

#### Scenario: No data

- **WHEN** no years are available and the import adds none
- **THEN** no calculation runs and the empty state remains

### Requirement: Global calculation controls

The top bar MUST contain the year selector on every view. Selecting a year MUST load that year's results without any further action, keeping the current view; the year selector MUST be disabled while results are loading. There MUST NOT be a separate Calculate button. If loading fails, the Workspace view MUST be shown with the error.

#### Scenario: Calculate from a report view

- **WHEN** the user selects another year while viewing Dividends
- **THEN** the Dividends view stays open and shows the selected year's results

#### Scenario: Calculation fails

- **WHEN** loading the selected year fails
- **THEN** the Workspace view is shown with the error and previous results are unchanged

### Requirement: Calculation on its own tab

The progress indicator and the calculation status or error messages MUST be located on the Tax Calculation tab, and the year selector MUST be disabled while results are loading.

#### Scenario: Calculation fails

- **WHEN** the backend returns an error for a calculation
- **THEN** the error is shown on the Tax Calculation tab and any previously displayed Dashboard results remain unchanged
