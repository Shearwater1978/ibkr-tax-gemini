# Design

## Context

The backend (`gui/backend/api.py`) already serves the portal at `http://127.0.0.1:8000/` and reads `.env` through `python-decouple`, so environment variables override it. It listens on `127.0.0.1` only and opens reports with `open` / `startfile` / `xdg-open`. The CLI reads `data/` and writes `output/` relative to the project root; the database path comes from `DATABASE_PATH` (default `db/ibkr_history.db.enc`).

## Goals / Non-Goals

- Goals: run the portal and the CLI without installing Python or Node on the host; keep data, key and reports on the host; keep the same security limits as the local setup.
- Non-goals: Electron in a container; IB live or Web API sync from the container; publishing an image to a registry; running on a server for other users.

## Decisions

- **Image layout.** Multi-stage build on `python:3.12-slim` (Debian trixie). The build stage installs compilers and `libsqlcipher-dev` and builds wheels; the final stage installs the wheels and the runtime SQLCipher library only. Debian trixie ships SQLCipher 4, which matches the database created by a local installation; bookworm ships SQLCipher 3, whose default format differs. The image checks at build time that `sqlcipher3` reports a 4.x version.
- **Working directory `/app`.** The source is copied to `/app`, so `main.py` and the backend find `data/`, `db/` and `output/` at the same relative paths. Compose mounts `./data`, `./db` and `./output` there and passes `.env` with `env_file`.
- **Exposure.** In the container `API_HOST=0.0.0.0`; compose publishes `127.0.0.1:8000:8000`, so only the host can reach the portal, as today. The CORS rule stays (the portal is same-origin).
- **User.** A fixed non-root user. On Linux compose maps it to the caller's UID/GID (`user: "${UID:-1000}:${GID:-1000}"`) so files written to the mounts belong to the user; Docker Desktop on macOS and Windows handles ownership itself.
- **Settings instead of a single "container mode".** `API_HOST`, `REPORT_DELIVERY` and `IB_INTEGRATIONS` are independent and default to today's behavior, so the desktop app and local runs are unchanged. Compose sets the container values.
- **Report download.** New `GET /download/{excel|pdf}/{year}` generates the report as `/open` does and returns it as an attachment. With `REPORT_DELIVERY=download`, `/open/...` refuses with 409 instead of calling a desktop program. The portal reads `/health` and labels the buttons "Download Excel/PDF".
- **IB integrations off.** With `IB_INTEGRATIONS=false`, the four `/ib/...` endpoints return 403 with a short message and never connect; the portal hides the two IB cards. `ib_insync` stays installed because the modules import it; it is never used.
- **Requirements split.** `requirements.txt` keeps runtime packages; `requirements-dev.txt` starts with `-r requirements.txt` and adds test, lint and format tools. CI and the README development setup install `requirements-dev.txt`.
- **Makefile as a thin wrapper.** Targets only call `docker compose` (`build`, `up`, `down`, `logs`, `import`, `report YEAR=...`, `coverage SALES=...`, `dedupe` / `dedupe-apply`, `shell`, `help`), so they add no logic of their own. `make` is not installed by default on Windows, so the README lists the compose command next to every target. The Makefile targets the container only; local (non-Docker) commands stay as documented today.
- **CI.** A separate job builds the image with `docker build` (no push). The existing `build` job stays as it is apart from the install line.

## Risks / Trade-offs

- SQLCipher version drift between host and image would make the database unreadable in one of them. Mitigated by the build-time version check and a README note.
- A build context that includes personal data would leak it into image layers. Mitigated by a `.dockerignore` that mirrors the never-commit list and by a test that compares the two lists.
- `requirements.txt` lists `httpx2`. It is presumably only needed by the FastAPI test client; it moves to `requirements-dev.txt` and is not installed in the image. Whether it is the intended package should be confirmed separately.

## Migration

None for existing users: without the new settings everything behaves as before. Developers install `requirements-dev.txt` instead of `requirements.txt`.
