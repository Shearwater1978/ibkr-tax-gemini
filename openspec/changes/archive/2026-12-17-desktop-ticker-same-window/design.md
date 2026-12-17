# Design

## Context

The ticker page is a mode of the same `index.html` (`body.ticker-mode`), built from the snapshot that the dashboard saves after each calculation. In a browser it is reached through `?ticker=SYM` in a new tab. The Electron preload exposes `window.taxApi`, which a browser page does not have.

## Decisions

- **Detect the desktop application by `window.taxApi`.** No new preload API is needed.
- **Show the ticker page in place, without reloading.** In the desktop application a click on a ticker link is intercepted and the page switches to ticker mode; going back only removes ticker mode. The top bar stays visible in this mode (the stand-alone browser tab still hides it), and selecting a view leaves ticker mode. The dashboard state (selected year, open view, filters, scroll position) stays in memory. Navigating to `?ticker=SYM` instead would reload the page and lose that state.
- **Refuse every new window in Electron.** After this change the page never needs a second window, so `setWindowOpenHandler` denies all requests, including modifier and middle clicks on links. The navigation guard for the main window is unchanged.

## Risks

- A background import that finishes while the ticker page is shown updates the snapshot. The ticker page is re-rendered from the new snapshot so that it does not show stale numbers.
