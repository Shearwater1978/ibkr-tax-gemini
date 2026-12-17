# Proposal

## Why

The per-ticker chart on the Dashboard shows coloured slices without saying which ticker each slice is, so it is hard to read. The ticker table next to it scrolls inside a fixed height, and nothing shows that more rows sit below the visible ones.

## What Changes

- Hovering a chart slice shows a card with the ticker (or "Other" with the number of tickers it groups), its share, realized P&L, dividends, and total result in the selected display currency.
- While rows sit below the visible part of the ticker table, its bottom edge fades out and a small "↓ N more" button over it shows how many rows are below; selecting it scrolls the table down. The fade and the button disappear at the end of the list.
- A fourth Dashboard tile shows the number of tickers with sales or dividends in the year; with a table filter it also says how many match.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-portal`: the per-ticker breakdown explains chart slices on hover and indicates more rows in the table.

## Impact

- Code: `gui/ui/index.html` only (styles, chart hover, table hint).
- Docs: README and wiki mention the chart hover and the scrolling table.
- No Python, API, database or tax-logic changes.
