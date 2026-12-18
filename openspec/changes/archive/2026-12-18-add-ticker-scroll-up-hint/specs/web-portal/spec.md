## MODIFIED Requirements

### Requirement: Per-ticker breakdown

The Dashboard MUST present a per-ticker breakdown as a proportional chart and a table with ticker, number of sales, P&L, gross dividends, and share. Share MUST be derived from the ticker's absolute P&L plus dividends relative to the total, and ticker symbols MUST be rendered as text, not markup. The number of tickers MUST be shown, hovering a chart slice MUST identify it, and the table MUST indicate when more rows sit below or above its visible part.

#### Scenario: Losing ticker

- **WHEN** a ticker has negative P&L
- **THEN** it still receives a proportional share and its P&L is shown as negative

#### Scenario: Unsafe ticker text

- **WHEN** a ticker value contains markup characters
- **THEN** they are displayed literally and not interpreted

#### Scenario: Ticker count

- **WHEN** a calculation is shown on the Dashboard
- **THEN** a tile shows the number of tickers with sales or dividends in the year, and while the table is filtered it also shows how many tickers match

#### Scenario: Hover a chart slice

- **WHEN** the user hovers a slice of the chart
- **THEN** a card shows the ticker, or "Other" with the number of grouped tickers, with its share, realized P&L, dividends, and total result in the selected display currency

#### Scenario: More rows below

- **WHEN** the ticker table has rows below its visible part
- **THEN** its bottom edge fades out and a control over it shows how many rows are below and scrolls the table down when selected, and both disappear once the end of the list is reached

#### Scenario: More rows above

- **WHEN** the ticker table is scrolled so that rows sit above its visible part
- **THEN** its top edge under the column headers fades out and a control over it shows how many rows are above and scrolls the table up when selected, and both disappear once the start of the list is reached, while the column headers stay fully visible
