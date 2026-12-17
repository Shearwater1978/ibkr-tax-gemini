# Tasks

## 1. Desktop ticker page

- [x] 1.1 Show the ticker page in the same window in the desktop application, with back navigation (link and Escape) that restores the previous view; keep the new tab in the browser
- [x] 1.2 Refuse every new window in `gui/main.js`
- [x] 1.3 Verify with an Electron smoke test and inline scripts with `node --check`; manual check in the GUI

## 2. Docs and checks

- [x] 2.1 Update README and wiki
- [x] 2.2 `openspec validate --strict`, `black --check .`, flake8 and `pytest` pass
