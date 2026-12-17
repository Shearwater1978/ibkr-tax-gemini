# Design

## Context

`save_to_database` deduplicates by `SourceKey`, a SHA-256 over the record fields including the raw description. The mobile clients (broker-companion) compute the same key, and `tests/test_mobile_fixtures.py` pins it, so the key cannot change without a coordinated mobile release. For trades and corporate actions the stored `Description` column equals the description that went into the key; dividend and tax rows store a fixed text.

`check_coverage` builds one `TradeMatcher` over every instrument's events, and `_normalize_event` drops `description`, so `TradeMatcher._action_group` never links merger removals to additions in coverage.

## Goals / Non-Goals

**Goals:**
- Stop new case-variant duplicates at import and let the user remove stored ones explicitly.
- Turn unmatched-inventory failures into actionable CLI output.
- Make coverage independent of unrelated instruments.

**Non-Goals:**
- Changing `SourceKey`, the FIFO engine, NBP handling or mobile parity fixtures.
- Deleting stored rows automatically.
- Detecting duplicates of dividend or tax rows (their stored description is fixed, so variants cannot be told apart).

## Decisions

1. **Second signature beside `SourceKey`.** A new module `src/duplicates.py` defines a signature over the stored row fields (date, type, ticker, quantity, price, currency, amount, fee, split ratio) plus the description with whitespace collapsed and case folded. Two rows are case-variant duplicates when signatures match **and** their literal descriptions differ. The literal-difference condition keeps today's behaviour for rows `SourceKey` already treats as distinct (identical text but different hashed amounts), so the new check only catches the reported defect.
   *Alternative:* normalize inside `SourceKey` — rejected: breaks mobile parity and needs a key migration.
2. **Import check runs on the stored representation.** Signatures are taken from the tuple about to be inserted and from existing rows, so floats compare the same way they are stored. Only non-dividend/tax rows take part.
3. **Explicit cleanup tool.** `tools/dedupe_transactions.py` previews by default; `--apply` deletes inside one transaction. In each group the first literal description seen (lowest row id) is kept; rows with any other literal variant are deleted. Rows are never removed implicitly during import or calculation.
4. **Hints computed from the loaded rows.** On `CalculationError`, `main.py` asks `src/duplicates.py` for a hint built from the rows it already loaded; no extra DB access, no data printed beyond counts and the command.
5. **Coverage isolation by corporate-action component.** For each request, coverage keeps events of tickers connected to the requested ticker through corporate-action groups (`TradeMatcher._action_group`: same date and description stem), computed transitively. Descriptions are now passed to the matcher so merger carry-over keeps acquisition dates.
   *Alternative:* run full FIFO and swallow errors of other tickers — rejected: one exception aborts the whole matcher run.

## Risks / Trade-offs

- [Two genuinely distinct events whose descriptions differ only in case] → practically absent in IBKR exports; the tool previews before deleting.
- [A group where the second literal variant has more rows than the first] → the tool deletes all rows of other variants; the preview lists them so the user can check before `--apply`.
- [Isolation misses a link not expressed as a corporate-action group] → such links do not reach FIFO carry-over today either, so the result matches the normal calculation.

## Migration Plan

No schema change. Users with an affected database run `python tools/dedupe_transactions.py`, review, then `--apply`. Rollback: restore the database backup taken before `--apply`.
