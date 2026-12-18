# Design

## Context

The ticker table scrolls inside `.table-scroll` (max height 360 px) with a sticky header row. The bottom hint is a CSS mask on the scroll box (`.more-below`) and an absolutely placed `.more-pill` in `.scroll-wrap`; `updateScrollHint()` runs on scroll, on resize and after each render, and counts rows whose bottom lies below the box.

## Goals / Non-Goals

**Goals:** a top hint that mirrors the bottom one in look, wording and behavior; both hints can show at once; headers never fade.

**Non-Goals:** "jump to top/bottom" buttons, hints for other tables, keyboard shortcuts.

## Decisions

- **One mask for both edges.** A CSS mask applies to the whole scroll box, the sticky header included. The mask keeps the header band fully opaque (its height comes from the header row and is set as a CSS variable), then fades from transparent at the header's bottom edge to opaque about 56 px lower. With rows below as well, the same gradient also fades the bottom edge. Alternative considered: an overlay gradient element; rejected because it must match the card color in both themes and would cover clicks.
- **Counting rows above.** A row counts as above when its top edge is above the header's bottom edge, i.e. it is at least partly hidden. This mirrors the bottom count (rows whose bottom edge is below the box).
- **Pill placement and action.** Same `.more-pill` style, placed just under the header row; the label is "↑ N above". Selecting it scrolls up by 80 % of the box height, the same step as the bottom pill.
- **Shown when** the scroll offset is more than 2 px, the same threshold as the bottom hint.

## Risks / Trade-offs

- [The top pill covers the first visible row] → it sits over the faded band, like the bottom pill, and the row stays reachable by scrolling.
- [Header height changes with font size or zoom] → it is measured in `updateScrollHint()`, which already runs on resize.
