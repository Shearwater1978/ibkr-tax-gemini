# Tasks

## 1. Backend settings

- [x] 1.1 Add `API_HOST`, `REPORT_DELIVERY` and `IB_INTEGRATIONS` (defaults keep today's behavior); report delivery mode and IB availability in `/health`
- [x] 1.2 Add `GET /download/{excel|pdf}/{year}`; refuse `/open/...` with 409 in download mode
- [x] 1.3 Refuse the `/ib/...` endpoints with 403 when IB integrations are off
- [x] 1.4 Tests in `tests/test_api.py` for the settings, download, 409 and 403 cases

## 2. Portal

- [x] 2.1 Read `/health`; label report buttons "Download" and save the file through the browser in download mode
- [x] 2.2 Hide the IB cards on the Workspace page when integrations are off
- [x] 2.3 Verify inline scripts with `node --check` and with an Electron smoke test (default settings unchanged)

## 3. Image

- [x] 3.1 Split `requirements.txt` into runtime and `requirements-dev.txt`; update CI install step and README development setup
- [x] 3.2 Add multi-stage `Dockerfile` (Python 3.12, SQLCipher 4 check, non-root user)
- [x] 3.3 Add `.dockerignore` mirroring the never-commit list and a test that keeps it in line with `.gitignore`
- [x] 3.4 Add `compose.yaml` (loopback port, mounts, `env_file`, container settings, UID/GID)
- [x] 3.5 Add a `Makefile` wrapping the compose commands, with `make help`
- [x] 3.6 Add a CI job that builds the image without pushing
- [x] 3.7 Build the image locally and check through the Make targets: portal starts, import with synthetic CSV in a scratch directory, report download, IB endpoints refused, no personal files in the image

## 4. Docs and checks

- [x] 4.1 README and wiki: build and run, mounts, `.env`, Make targets with their compose equivalents, limits (no Electron, no IB sync), Linux UID note
- [x] 4.2 `openspec validate --strict`, `black --check .`, flake8 and `pytest` pass
