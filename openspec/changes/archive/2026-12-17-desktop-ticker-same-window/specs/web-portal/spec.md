## RENAMED Requirements

- FROM: `### Requirement: Ticker page in a new tab`
- TO: `### Requirement: Ticker page`

## MODIFIED Requirements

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
