# Spec Delta

## ADDED Requirements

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
