## MODIFIED Requirements

### Requirement: Visual theme

The portal MUST offer a light theme and a dark theme, both with the card-based layout and the shared top navigation bar, with gains and losses distinguished by color in addition to sign. The light theme MUST be used when the user has not chosen a theme. A control in the top navigation bar MUST switch between the two themes. The choice MUST be remembered on that browser or desktop app and applied to every page, including the ticker page, from the first paint of the page. Gains, losses, links and muted text MUST stay readable in both themes. The theme MUST NOT change the generated PDF or Excel reports.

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
