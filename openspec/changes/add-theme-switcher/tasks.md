# Tasks

## 1. Theme variables

- [x] 1.1 In `gui/ui/index.html`, move every hard-coded color (CSS and the "Other" slice in JS) to CSS variables; dark values unchanged. Verify: outside the variable blocks, `grep -nE "#[0-9a-fA-F]{3,6}\b|rgba?\(" gui/ui/index.html` finds only the chart palette.
- [x] 1.2 Make `:root` the light palette and `:root[data-theme="dark"]` the current dark palette. Verify: with `data-theme="dark"` the dashboard looks as before (screenshot comparison).

## 2. Switch

- [x] 2.1 Add the early `<head>` script: read `taxTheme` from `localStorage` and set `data-theme`; light when nothing valid is stored or storage throws. Verify: a fresh profile opens light; with `taxTheme=dark` the first paint is dark.
- [ ] 2.2 Add the sun/moon toggle switch to the top bar (`role="switch"`, `aria-checked`, `title`; the knob shows the active theme). It flips the theme and saves it; the "Other" slice uses `var(--other-slice)`, so the donut follows without a redraw. Verify: clicking switches without reload and survives a reload, both in the browser and in the desktop app (ticker page included).
- [x] 2.3 Add a test in `tests/` that checks `index.html` has the light default, the dark variable block, the early theme script and the switch button. Verify: `pytest -v` passes.

## 3. Demo and docs

- [x] 3.1 In `gui/scripts/record-demo.js`, set `taxTheme` before loading the portal and drop the injected portal CSS. Verify: `make demo` and `DEMO_THEME=dark make demo` both record the theme without injection.
- [x] 3.2 Re-record `docs/demo.gif` (light, ≤ 5 MB). Remove the README caption about the injected style, and mention the theme switch in README and SPECIFICATION. Verify: the GIF opens and the README reads correctly.
- [x] 3.3 Run `black --check .`, flake8 (blocking set) and `pytest -v`. Verify: all pass.
