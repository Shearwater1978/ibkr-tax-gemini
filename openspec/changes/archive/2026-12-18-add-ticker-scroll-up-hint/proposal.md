# Proposal

## Why

In the Dashboard's per-ticker table, a pill and a faded bottom edge show how many rows are still below. Nothing shows the rows already scrolled past: once the user scrolls down, the table looks the same as at the top, and the way back is only the scroll wheel.

## What Changes

- While rows sit above the visible part of the ticker table, its top edge (just under the column headers) fades out and a pill over it shows how many rows are above, for example "↑ 12 above".
- Selecting the pill scrolls the table up by about a screen. The pill and the fade disappear at the top of the list.
- It mirrors the existing "↓ N more" pill at the bottom: same look, in both the light and the dark theme. The column headers stay readable.
- The demo recorder uses the new pill to scroll back up instead of a script call; `docs/demo.gif` is re-recorded.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-portal`: the "Per-ticker breakdown" requirement also indicates rows above the visible part of the table (new scenario "More rows above").

## Impact

- `gui/ui/index.html`: a second pill at the top of the table, a top fade, counting rows above, scroll-up on click.
- `gui/scripts/record-demo.js`, `docs/demo.gif`: use the new pill; re-record.
- `tests/`: a check that the page has the new pill.
- No backend, API, database or tax-logic changes. No new dependencies.
