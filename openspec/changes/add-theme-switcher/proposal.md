# Proposal

## Why

The portal and the desktop app have only a dark theme. Some users read better on a light background, and the README demo already shows a light look that the portal cannot produce. That look is CSS injected by the recorder, so the README caption has to say the product looks different.

## What Changes

- The portal (browser and desktop app, both served from `gui/ui/index.html`) gets a light theme next to the existing dark one.
- **Light is the default** when the user has not chosen a theme yet. This changes what existing users see on first start after the update.
- A sun/moon button in the top navigation bar switches between light and dark. The choice is remembered per browser or desktop app and applies to every page, including the ticker page.
- The page opens in the remembered theme straight away, without flashing the other theme while it loads.
- Gains, losses and links keep readable contrast in both themes. Generated PDF and Excel reports are unchanged.
- The demo recorder (`gui/scripts/record-demo.js`) switches the real theme instead of injecting CSS. The README caption about the injected style goes away.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-portal`: the "Visual theme" requirement changes from "MUST use a dark theme" to a light (default) and a dark theme with a remembered switch in the top bar.

## Impact

- `gui/ui/index.html`: CSS variables per theme, replacing hard-coded dark colors; a theme button in the top bar; an early script in `<head>` that applies the saved theme.
- `gui/scripts/record-demo.js`, `README.md`: record with the real light theme; drop the caption.
- No backend, API, database or tax-logic changes. No new dependencies.
