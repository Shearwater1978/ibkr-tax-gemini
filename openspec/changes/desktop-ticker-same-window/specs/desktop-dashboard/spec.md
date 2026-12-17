## ADDED Requirements

### Requirement: Single application window

The desktop application MUST show all of its views in one window and MUST refuse every request from the page to open another window.

#### Scenario: Page requests a new window

- **WHEN** the page asks to open a window, for example through a link with a new-tab target or a modifier click
- **THEN** no window is opened and the current window stays as it is
