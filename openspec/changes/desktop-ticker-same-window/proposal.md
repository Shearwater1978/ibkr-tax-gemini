# Proposal

## Why

In the desktop application a click on a ticker opens a second operating-system window, because the link targets a new browser tab and Electron has no tabs. The user has to manage extra windows, and the dashboard view is covered.

## What Changes

- In the desktop application a click on a ticker shows the ticker page in the same window. The top bar stays available. A Back button, the link back to the dashboard, or Escape returns to the previous view with its page, filters and scroll position; selecting a view in the top bar leaves the ticker page too.
- The desktop application opens no additional windows: every request to open one is refused.
- In a normal browser nothing changes: a ticker still opens in a new tab.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-portal`: the ticker page requirement covers both the browser (new tab) and the desktop application (same window).
- `desktop-dashboard`: the application uses a single window.

## Impact

- Code: `gui/ui/index.html` (ticker click handling, back navigation), `gui/main.js` (window-open handler), `gui/security.js` (comment).
- Docs: README and wiki describe the desktop behavior.
- No Python, API, database or tax-logic changes.
