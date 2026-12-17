## MODIFIED Requirements

### Requirement: Workspace tab

The portal MUST provide a single Workspace tab that shows, on one page, the Tax Calculation progress and status, the Data management controls (CSV import and, when the backend allows them, IB connections), and the FIFO coverage preflight. The separate Tax Calculation, Data, and Coverage tabs MUST NOT be present, and all their existing controls MUST keep working unchanged.

#### Scenario: All tools on one page

- **WHEN** the user opens the Workspace tab
- **THEN** calculation status, data controls, and the coverage check are all visible on the same page

#### Scenario: Existing controls keep working

- **WHEN** the user runs an import, an IB check, or a coverage check from the Workspace page
- **THEN** each behaves and reports its result as it did before

#### Scenario: IB integrations disabled

- **WHEN** the backend reports that IB integrations are disabled
- **THEN** the IB connection controls are not shown and CSV import stays available

## ADDED Requirements

### Requirement: Report delivery in the portal

When the backend reports the `download` delivery mode, the report buttons MUST be labelled as downloads and MUST save the generated file through the browser; otherwise they MUST open the report as before.

#### Scenario: Download mode

- **WHEN** the delivery mode is `download` and the user selects the Excel button
- **THEN** the browser saves the year's Excel report and no desktop program is started
