# transaction-import Specification

## Purpose
Keep the `transactions` table free of repeated broker records when the same events arrive from several exports, so FIFO sees every real event exactly once.

## Requirements

### Requirement: Case-variant duplicate records

Import MUST NOT store a trade or corporate-action record that repeats a stored or earlier batched record in every field except a description differing only by letter case or whitespace; it MUST count it as a skipped duplicate. The persisted deduplication key MUST stay unchanged, so keys shared with other clients remain valid.

#### Scenario: Same corporate action exported with different letter case

- **WHEN** two imported files contain the same merger removal, one described `... 59 FOR 500 (...)` and the other `... 59 for 500 (...)`
- **THEN** only one record is stored and the import reports one skipped duplicate

#### Scenario: Different events are kept

- **WHEN** two corporate-action records share all fields but their descriptions differ in words, not only in letter case or whitespace
- **THEN** both records are stored

### Requirement: Cleanup of stored duplicates

The system MUST provide a maintenance command that finds case-variant duplicates already stored in the database. By default the command MUST only report what it found and change nothing. With an explicit apply option it MUST delete the duplicates in a single transaction, keeping the earliest stored record of each group.

#### Scenario: Preview

- **WHEN** the user runs the cleanup command without the apply option on a database with one duplicated merger record
- **THEN** the command reports one duplicate and the database is unchanged

#### Scenario: Apply

- **WHEN** the user runs the cleanup command with the apply option
- **THEN** the later duplicate record is deleted, the earliest record remains, and a following calculation no longer reports unmatched inventory for that event
