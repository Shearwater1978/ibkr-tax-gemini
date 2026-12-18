# Tasks

## 1. Top hint

- [x] 1.1 In `gui/ui/index.html`, add a second pill (`#tickerAbove`, "↑ N above") at the top of the ticker table, styled like `.more-pill` and placed under the header row; selecting it scrolls the table up by 80 % of its height. Verify: after scrolling down, the pill shows the number of rows above and scrolls up when clicked.
- [x] 1.2 Extend `updateScrollHint()`: measure the header height, count rows above, show or hide the pill, and set one mask that fades the top edge under the header and/or the bottom edge. Verify: at the top only the bottom hint shows; in the middle both; at the end only the top one; the header never fades; light and dark themes both look right.
- [x] 1.3 Add a test in `tests/` that checks `index.html` has the top pill and its handler. Verify: `pytest -v` passes.

## 2. Demo and checks

- [x] 2.1 In `gui/scripts/record-demo.js`, scroll back up with the new pill instead of `scrollTo`. Re-record `docs/demo.gif` with `make demo` (≤ 5 MB). Verify: the GIF shows the top pill.
- [x] 2.2 Run `black --check .`, flake8 (blocking set) and `pytest -v`. Verify: all pass.
