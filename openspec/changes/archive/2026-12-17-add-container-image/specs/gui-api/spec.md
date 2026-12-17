## MODIFIED Requirements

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

## ADDED Requirements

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
