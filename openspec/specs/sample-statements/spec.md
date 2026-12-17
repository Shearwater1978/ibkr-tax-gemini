# sample-statements Specification

## Purpose
Fictional IBKR Activity Statements, committed under `sample_statements/` and regenerated deterministically by `tools/generate_sample_statements.py`, so anyone can try the import, calculations, portal and reports without real broker data.

## Requirements

### Requirement: Fictional sample statements

The repository MUST provide IBKR Activity Statement CSV files for the current year and the two previous years in `sample_statements/`. They MUST be generated, MUST use a fictional account holder and account number, and MUST NOT be derived from real statements; real public security identifiers MAY be used.

#### Scenario: No personal data

- **WHEN** the sample statements are inspected
- **THEN** the account holder is `Demo User`, the account is `U12345678`, and prices and quantities are invented

### Requirement: Reproducible generator

A generator in `tools/` MUST produce byte-identical files for the same seed and end date and MUST NOT access the network.

#### Scenario: Regenerate the committed files

- **WHEN** the generator runs with the seed and end date recorded in `sample_statements/README.md`
- **THEN** its output equals the committed files

### Requirement: Realistic portfolio activity

The statements MUST cover 20 to 30 instruments of dividend stocks, growth stocks, equity ETFs and bond ETFs in USD and EUR, with 10 to 12 trades per month and more buys than sales. They MUST include dividends with withholding tax, deposits, at least one stock split, open positions and net asset value, and a sale MUST never exceed the shares held.

#### Scenario: Monthly activity

- **WHEN** the trades of any complete month are counted
- **THEN** there are 10 to 12, and buys outnumber sales over each year

### Requirement: Usable with the project

Importing all sample statements and calculating every covered year MUST succeed without unmatched inventory, and the documentation MUST explain how to try the project on them.

#### Scenario: Import and calculate

- **WHEN** the sample statements are imported and each year is calculated
- **THEN** every year produces results with sales, dividends and open lots, and no calculation error
