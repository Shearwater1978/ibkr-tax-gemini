# year-results Specification

## Purpose
Keep the calculation result of every year ready in the encrypted database, so the dashboard can show it without recalculating unchanged data.

## Requirements

### Requirement: Results stored at import

After an import adds or confirms records, the system MUST calculate every year that has transactions and store each year's result in the encrypted database. A year whose calculation stops with a blocking diagnostic MUST be stored with that diagnostic. A failure of one year MUST NOT prevent storing the other years or fail the import.

#### Scenario: Import with several years

- **WHEN** the user imports statements covering 2021 to 2024
- **THEN** results for 2021, 2022, 2023 and 2024 are stored

#### Scenario: Year with unmatched inventory

- **WHEN** the 2022 calculation stops with `UNMATCHED_SELL`
- **THEN** the 2022 entry stores that diagnostic, the other years store their results, and the import succeeds

### Requirement: Stored result validity

A stored result MUST be used only while the transactions that the year's calculation reads and the calculation version are unchanged; otherwise the year MUST be calculated again and the stored result replaced. A used stored result MUST be identical to a fresh calculation of the same data.

#### Scenario: New transactions in a later year

- **WHEN** an import adds transactions dated only in 2025
- **THEN** stored results for 2024 and earlier stay valid and 2025 is recalculated

#### Scenario: Corrected history

- **WHEN** an import adds a 2021 purchase
- **THEN** stored results for 2021 and every later year are recalculated

#### Scenario: Application update changes the calculation

- **WHEN** the calculation version changes
- **THEN** every stored result is recalculated before it is shown

### Requirement: Storage failure fallback

If stored results cannot be read or written, the calculation MUST still return a freshly calculated result.

#### Scenario: Storage unavailable

- **WHEN** the stored results cannot be read
- **THEN** the year is calculated and returned as before
