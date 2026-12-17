# Security policy

## Supported versions

Only the latest release and `main` receive security fixes.

## Reporting a vulnerability

Please do not open a public issue. Report it privately through GitHub:
**Security → Report a vulnerability** on this repository. Include the affected version,
steps to reproduce, and the impact you see. You will get an answer within 14 days.

Never attach real broker statements, databases, `.env` files or keys to a report; use the
synthetic files in `sample_statements/` to reproduce.

## How data is protected

See [DOCS_SECURITY.md](DOCS_SECURITY.md) for database encryption and key rotation, and the
"Supply-chain security" section of the [README](README.md) for the checks that run on every
change and release.
