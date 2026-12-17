# Proposal

## Why

Running the tool needs Python 3.12 with SQLCipher bindings, and the desktop app also needs Node and Electron. Some users do not want to install these, or cannot install Python packages without breaking other local projects (no venv or similar). Many of them can build and run a Docker image locally.

## What Changes

- A `Dockerfile`, `compose.yaml` and `.dockerignore` build a local image with the backend, the browser portal and the CLI. Electron is not part of the image; the portal in a normal browser replaces it.
- The database, the statements and the reports stay on the host: `data/`, `db/` and `output/` are mounted, and `.env` is passed at run time. The build context excludes every file that must never be committed, so no personal data or key ends up in an image layer.
- The portal is published only on the host loopback (`127.0.0.1:8000`); the process in the container does not run as root.
- The image uses SQLCipher 4, so the same encrypted database opens inside and outside the container.
- In the container only CSV statement import is supported. The IB live and IB Web API integrations are switched off: their endpoints refuse with a clear error and the portal hides their controls.
- Reports are downloaded through the browser in the container instead of being opened by a desktop program. Outside the container the Open buttons behave as today.
- New backend settings, all defaulting to today's behavior: `API_HOST` (listen address), `REPORT_DELIVERY` (`open` or `download`), `IB_INTEGRATIONS` (`true` or `false`). `/health` reports the last two so the portal can adapt.
- A `Makefile` wraps the compose commands (build, start, stop, logs, import, reports for a year, coverage check, duplicate cleanup, shell), so no Python command has to be typed. Every target is also documented as a plain compose command for hosts without `make` (for example Windows without extra tools).
- Development tools move from `requirements.txt` to `requirements-dev.txt`, so the image installs only runtime packages.
- CI builds the image (no push) to keep the Dockerfile working.
- README and wiki describe building and running the image, the mounts, and the limits.

## Capabilities

### New Capabilities

- `container-deployment`: the local container image, its mounts, exposure, database compatibility and supported features.

### Modified Capabilities

- `gui-api`: report download, container-related settings in `/health`, refused IB endpoints when integrations are off.
- `web-portal`: download buttons and hidden IB controls depending on the backend settings.

## Impact

- New files: `Dockerfile`, `compose.yaml`, `.dockerignore`, `Makefile`, `requirements-dev.txt`.
- Code: `gui/backend/api.py` (settings, download endpoint, IB guard, listen address), `gui/ui/index.html` (download buttons, hidden IB cards).
- CI: `.github/workflows/python-app.yml` installs `requirements-dev.txt`; a separate job builds the image.
- Tests: `tests/test_api.py` for the settings, download endpoint and IB guard.
- No change to tax logic, the database schema, the CLI arguments, or the desktop app.
