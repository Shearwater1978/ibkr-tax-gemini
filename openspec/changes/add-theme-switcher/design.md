# Design

## Context

`gui/ui/index.html` is one page used three ways: the browser portal (served by FastAPI), the desktop app (Electron `loadFile`), and the ticker page (`?ticker=`, a new tab in the browser or the same window in the app). Its colors are CSS variables in `:root` plus about fifteen hard-coded dark colors: active tab and menu hover, pill and outline buttons, success button, disabled button, spinner, shadows, and the grey "Other" chart slice. The page CSP already allows inline scripts and styles. The page already keeps the display currency in `localStorage`.

## Goals / Non-Goals

**Goals:**
- One set of variables per theme. Every color on the page comes from a variable, so a future theme is only a new variable block.
- No flash of the wrong theme on load.

**Non-Goals:**
- Following the OS theme (`prefers-color-scheme`). The user chose light as the default and a two-state switch.
- Theming the PDF/Excel reports or the Electron window frame.
- Changing the chart's categorical palette. Its colors read on both backgrounds; only the "Other" slice takes a theme variable.

## Decisions

- **Theme as `data-theme` on `<html>`.** Light values go in `:root`, dark values in `:root[data-theme="dark"]`. Alternative: two stylesheets swapped at runtime. Rejected: an extra file for the CSP and the Docker allow-list, and a flash while it loads.
- **Early inline script in `<head>`.** It reads `localStorage` (key `taxTheme`, values `light` / `dark`) and sets `data-theme` before the body renders. Anything else, or storage that is blocked, means light. This works the same over `http://` and Electron's `file://`; each origin keeps its own choice, which matches "per browser or desktop app".
- **Hard-coded colors become variables** (`--tab-active`, `--accent-soft`, `--success-soft`, `--disabled-bg`, `--shadow`, `--other-slice`, …). The dark values are exactly today's colors, so the dark theme looks as it does now.
- **Button at the right end of the top bar**, after the status pill, kept visible on the browser ticker page. A toggle switch (`role="switch"`, `aria-checked` = dark): ☀ and ☾ at the ends of the track, and a coloured knob with the active theme's icon (amber sun on the left, violet moon on the right). Clicking it flips `data-theme` and saves the choice. The "Other" slice and its table dots use `var(--other-slice)` inline, so they change color with the theme without a redraw.
- **Light palette** starts from the one used for the README demo (`LIGHT_PORTAL` in the recorder). Green and red are darkened (`#128458`, `#d03b3b`) to keep contrast on white.
- **Recorder** sets `taxTheme` in the portal's `localStorage` before the first load (`DEMO_THEME`, default light), and the injected CSS goes away. The terminal and browser-frame styling stays in the recorder; it is not part of the portal.

## Risks / Trade-offs

- [Existing users see a light portal after updating] → The switch is visible in the top bar and remembered; mention it in the README.
- [A color missed in the conversion keeps its dark value in light mode] → Grep for hex/rgba literals outside the variable blocks, and check every page in both themes with a recording or screenshots (tasks 3.x).
- [Choices are kept per origin, so the portal on another port starts light again] → Acceptable; it is a display preference.
