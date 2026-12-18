## Purpose

Define the navigation, results presentation, and visual conventions of the renderer UI so the tax workflow is reviewable per ticker and consistent across tabs.

## Requirements

### Requirement: Tabbed navigation

The portal MUST provide top-level navigation with Dashboard, Tax Calculation, Data, and Coverage tabs, MUST show exactly one tab's content at a time, and MUST highlight the active tab.

#### Scenario: Switching tabs

- **WHEN** the user selects a tab
- **THEN** only that tab's content is visible and the tab is marked active

#### Scenario: Initial view

- **WHEN** the portal loads
- **THEN** the Dashboard tab is active

### Requirement: Calculation on its own tab

The progress indicator and the calculation status or error messages MUST be located on the Tax Calculation tab, and the year selector MUST be disabled while results are loading.

#### Scenario: Calculation fails

- **WHEN** the backend returns an error for a calculation
- **THEN** the error is shown on the Tax Calculation tab and any previously displayed Dashboard results remain unchanged

### Requirement: Dashboard results

The Dashboard MUST show an empty state with a link to the Tax Calculation tab until a calculation succeeds. After a successful calculation it MUST show the selected year, realized P&L, gross dividends, open lots, and the report-opening actions available for that year, and MUST switch to the Dashboard automatically.

#### Scenario: No calculation yet

- **WHEN** the Dashboard is opened before any successful calculation
- **THEN** an empty state is shown and no result values are displayed

#### Scenario: Successful calculation

- **WHEN** a calculation succeeds
- **THEN** the portal shows the Dashboard with results labelled by the calculated year

#### Scenario: Sign coloring

- **WHEN** realized P&L is negative
- **THEN** it is visually distinguished from a non-negative value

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

### Requirement: Large portfolio usability

For portfolios with many tickers, the chart MUST group the smallest tickers into a single "Other" slice beyond a fixed maximum number of slices, and the table MUST remain scrollable and searchable by ticker.

#### Scenario: Many tickers

- **WHEN** the breakdown contains more tickers than the maximum slice count
- **THEN** the chart shows the largest tickers individually plus one "Other" slice, and the table still lists every ticker

### Requirement: Visual theme

The portal MUST offer a light theme, used when the user has not chosen one, and a dark theme, both with the card-based layout and the shared top navigation bar, with gains and losses distinguished by color in addition to sign. A control in the top navigation bar MUST switch between them, and the choice MUST be remembered on that browser or desktop app.

#### Scenario: Reference consistency

- **WHEN** a screen is rendered
- **THEN** it uses the palette of the active theme, cards, and the top navigation bar across all tabs

#### Scenario: First start

- **WHEN** the portal opens and no theme has been chosen on this browser or desktop app
- **THEN** it is shown in the light theme

#### Scenario: Switching the theme

- **WHEN** the user activates the theme control in the top navigation bar
- **THEN** the portal switches to the other theme at once, without reloading, and the control shows which theme it switches to next

#### Scenario: Remembered choice

- **WHEN** the user chose the dark theme and later opens the portal or a ticker page again on the same browser or desktop app
- **THEN** the page is shown in the dark theme from its first paint, without showing the light theme first

#### Scenario: Readable in both themes

- **WHEN** a page is shown in either theme
- **THEN** gains, losses, links and muted text stay readable against its background

#### Scenario: Reports not themed

- **WHEN** a PDF or Excel report is generated while either theme is active
- **THEN** the report is the same as with the other theme

### Requirement: Dividends tab

The portal MUST provide a Dividends tab, in addition to the existing tabs, that lists the dividend payments of the most recently calculated year with date, ticker, currency, exchange rate, gross amount, tax withheld, and net amount in PLN. Before any successful calculation it MUST show an empty state linking to the Tax Calculation tab. A failed calculation MUST NOT replace previously displayed dividends.

#### Scenario: Payments listed

- **WHEN** a calculation succeeds with dividend payments
- **THEN** the Dividends tab lists each payment with its gross, withheld, and net amounts

#### Scenario: No calculation yet

- **WHEN** the Dividends tab is opened before any successful calculation
- **THEN** an empty state is shown instead of an empty table

#### Scenario: Year without dividends

- **WHEN** a calculation succeeds with no dividends
- **THEN** the tab states that no dividends were received and shows zero totals

### Requirement: Dividends totals

The Dividends tab MUST show a totals row for gross, withheld, and net amounts that covers all payments of the year regardless of the active filter or page, and MUST also show the filtered totals when a filter is active.

#### Scenario: Filter active

- **WHEN** the user filters by ticker
- **THEN** the table shows only matching payments and the filtered totals are shown alongside the unfiltered year totals

### Requirement: Dividends table navigation

The Dividends table MUST support filtering by ticker, sorting by any column, and pagination with a selectable page size, and MUST render ticker text without interpreting markup.

#### Scenario: Pagination

- **WHEN** there are more payments than the page size
- **THEN** only one page is shown with a position indicator such as "Showing 1-25 of 64", and the user can move between pages

#### Scenario: Sorting

- **WHEN** the user selects a column header
- **THEN** rows are ordered by that column and selecting it again reverses the order

### Requirement: Analytics tab

The portal MUST provide an Analytics tab showing, for the most recently calculated year, summary cards for realized P&L, gross dividends, total result (their sum), and number of tickers, and a per-ticker table with ticker, number of sales, realized P&L, gross dividends, and total result in PLN. Before any successful calculation it MUST show an empty state, and a failed calculation MUST NOT replace previously displayed data.

#### Scenario: Table listed

- **WHEN** a calculation succeeds
- **THEN** the Analytics tab shows the summary cards and one row per ticker

#### Scenario: No calculation yet

- **WHEN** the Analytics tab is opened before any successful calculation
- **THEN** an empty state is shown instead of a table

### Requirement: Analytics table navigation

The Analytics table MUST support filtering by ticker, sorting by any column, pagination with a selectable page size, a toggle to hide tickers without sales, and a totals row covering all tickers of the year regardless of filter or page. Ticker text MUST be rendered without interpreting markup and positive and negative amounts MUST be visually distinguished.

#### Scenario: Sorting

- **WHEN** the user selects a column header
- **THEN** rows are ordered by that column and selecting it again reverses the order

#### Scenario: Hide tickers without sales

- **WHEN** the toggle is enabled
- **THEN** tickers with zero sales are hidden and the year totals are unchanged

### Requirement: Portfolio tab

The portal MUST provide a Portfolio tab with the open positions after the most recently calculated year: summary cards for ticker count, open lot count, and total cost in PLN, and a per-ticker table with ticker, currency, quantity, lot count, total cost in PLN, average cost per share in PLN, and oldest buy date. Before any successful calculation it MUST show an empty state; a failed calculation MUST NOT replace displayed data; a year without open positions MUST say so with zero totals.

#### Scenario: Positions listed

- **WHEN** a calculation succeeds with open lots
- **THEN** the Portfolio tab shows one row per ticker with aggregated quantity and cost

#### Scenario: No calculation yet

- **WHEN** the Portfolio tab is opened before any successful calculation
- **THEN** an empty state is shown instead of a table

#### Scenario: No open positions

- **WHEN** a calculation succeeds with no open lots
- **THEN** the tab states there are no open positions and shows zero totals

### Requirement: Portfolio lot details

Each ticker row MUST be expandable to show its individual open lots with buy date, quantity, cost per share in the original currency, and total cost in PLN.

#### Scenario: Expand a ticker

- **WHEN** the user expands a ticker row
- **THEN** the lots of that ticker are listed, and collapsing hides them

### Requirement: Portfolio table navigation

The Portfolio table MUST support filtering by ticker, sorting by any column, pagination with a selectable page size, and a totals row covering all tickers regardless of filter or page, and MUST render ticker text without interpreting markup.

#### Scenario: Filter and sort

- **WHEN** the user filters by ticker and selects a column header
- **THEN** only matching tickers are shown, ordered by that column, with year totals unchanged

### Requirement: Reports navigation menu

The top bar MUST group the Dividends, Analytics, and Portfolio views under a "Reports" dropdown menu, opened by click and closed by selecting an item, clicking outside, or pressing Escape. The "Reports" entry MUST appear active whenever one of its views is shown.

#### Scenario: Open a report from the menu

- **WHEN** the user opens the Reports menu and selects Analytics
- **THEN** the Analytics view is shown, the menu closes, and the Reports entry is highlighted

#### Scenario: Dismiss the menu

- **WHEN** the menu is open and the user presses Escape or clicks elsewhere
- **THEN** the menu closes without changing the current view

### Requirement: Global calculation controls

The top bar MUST contain the year selector on every view. Selecting a year MUST load that year's results without any further action, keeping the current view; the year selector MUST be disabled while results are loading. There MUST NOT be a separate Calculate button. If loading fails, the Workspace view MUST be shown with the error.

#### Scenario: Calculate from a report view

- **WHEN** the user selects another year while viewing Dividends
- **THEN** the Dividends view stays open and shows the selected year's results

#### Scenario: Calculation fails

- **WHEN** loading the selected year fails
- **THEN** the Workspace view is shown with the error and previous results are unchanged

### Requirement: Workspace tab

The portal MUST provide a single Workspace tab that shows, on one page, the Tax Calculation progress and status, the Data management controls (CSV import and, when the backend allows them, IB connections), and the FIFO coverage preflight. The separate Tax Calculation, Data, and Coverage tabs MUST NOT be present, and all their existing controls MUST keep working unchanged.

#### Scenario: All tools on one page

- **WHEN** the user opens the Workspace tab
- **THEN** calculation status, data controls, and the coverage check are all visible on the same page

#### Scenario: Existing controls keep working

- **WHEN** the user runs an import, an IB check, or a coverage check from the Workspace page
- **THEN** each behaves and reports its result as it did before

#### Scenario: IB integrations disabled

- **WHEN** the backend reports that IB integrations are disabled
- **THEN** the IB connection controls are not shown and CSV import stays available

### Requirement: Automatic data loading on start

On start, once the backend is ready, the portal MUST show the stored results of the latest year on the Dashboard without user action and then import the statement files; it MUST reload the years and refresh the results when that import adds records. A failed import MUST NOT prevent showing stored data. With no years the portal MUST NOT calculate, MUST leave manual import available, and MUST show the latest year once an import adds records.

#### Scenario: Start with data

- **WHEN** the portal starts with stored data
- **THEN** the Dashboard shows results for the latest year without waiting for the import

#### Scenario: Import adds records

- **WHEN** the start-up import adds records
- **THEN** the years are reloaded and the Dashboard shows the recalculated latest year

#### Scenario: Import fails

- **WHEN** the automatic import fails but years exist in storage
- **THEN** the latest year is still shown and the import error is visible in the Workspace

#### Scenario: No data

- **WHEN** no years are available and the import adds none
- **THEN** no calculation runs and the empty state remains

### Requirement: Currency switcher

The top bar MUST offer a currency selector with PLN, USD, and EUR. Selecting a currency MUST convert every monetary amount in the Dashboard, Dividends, Analytics, and Portfolio views, including totals and summary cards, at the display rates of the last calculation, labelled with that currency. The selection MUST persist between sessions and fall back to PLN without a rate; a note MUST say conversion is display-only. Original-currency fields and the exchange-rate column MUST NOT be converted.

#### Scenario: Switch to USD

- **WHEN** a calculation has succeeded and the user selects USD
- **THEN** all amounts in the views are shown in USD at the displayed rate and the labels say USD

#### Scenario: No calculation yet

- **WHEN** no calculation has succeeded
- **THEN** only PLN is selectable

#### Scenario: Rate unavailable

- **WHEN** the display rate for a currency is missing from the calculation response
- **THEN** that currency is disabled and PLN is shown

### Requirement: Ticker page

Every ticker in the Dashboard, Dividends, Analytics, and Portfolio views MUST link to a ticker page for the most recently calculated year. In a browser the page MUST open in a new tab; in the desktop application it MUST replace the current view in the same window, and returning MUST restore the previous view. The page MUST link back to the portal and render ticker text without interpreting markup.

#### Scenario: Open a ticker

- **WHEN** the user selects a ticker in any table in a browser
- **THEN** a new browser tab opens with the ticker page and the original view stays unchanged

#### Scenario: Open a ticker in the desktop application

- **WHEN** the user selects a ticker in any table in the desktop application
- **THEN** the ticker page is shown in the same window and no new window opens

#### Scenario: Return from a ticker in the desktop application

- **WHEN** the user selects Back, follows the link back, or presses Escape on the ticker page in the desktop application
- **THEN** the previous view is shown again with its selected year, filters, and scroll position

#### Scenario: Navigation on the ticker page in the desktop application

- **WHEN** the ticker page is shown in the desktop application
- **THEN** the top bar with the views, currency, and year stays available, and selecting a view leaves the ticker page

#### Scenario: Ticker page content

- **WHEN** the ticker page is opened and a calculation was saved
- **THEN** it shows realized P&L, dividends, total result, open cost, and share of total open cost, and tables of the ticker's sales, dividend payments, and open lots in the selected display currency

#### Scenario: No calculation available

- **WHEN** the ticker page is opened and no calculation was saved
- **THEN** an empty state is shown instead of tables

#### Scenario: Ticker without activity in a table

- **WHEN** a ticker has no sales, dividends, or open lots
- **THEN** the corresponding table states that there are none

### Requirement: Ticker hover card

Hovering or focusing a ticker anywhere in the portal MUST show a card with its share of total open cost, realized P&L, dividends, and total result in the selected display currency, and the card MUST disappear when the pointer or focus leaves the ticker or Escape is pressed.

#### Scenario: Hover a ticker

- **WHEN** the user hovers a ticker
- **THEN** a card shows its share of open cost as a percentage, realized P&L, dividends, and total result

#### Scenario: Leave the ticker

- **WHEN** the pointer leaves the ticker
- **THEN** the card is hidden

### Requirement: Report delivery in the portal

When the backend reports the `download` delivery mode, the report buttons MUST be labelled as downloads and MUST save the generated file through the browser; otherwise they MUST open the report as before.

#### Scenario: Download mode

- **WHEN** the delivery mode is `download` and the user selects the Excel button
- **THEN** the browser saves the year's Excel report and no desktop program is started
