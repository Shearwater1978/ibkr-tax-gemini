"""Regenerate the hashed lock files from their requirements files.

Run with Python 3.12, the version CI and the Docker image use, with pip-tools installed:

    python tools/update_locks.py

The CI job "lock" runs this script and fails if any lock file changes.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# requirements file -> hashed lock generated from it
LOCKS = {
    "requirements.txt": "requirements-lock.txt",
    "requirements-dev.txt": "requirements-dev-lock.txt",
    "requirements-ci.txt": "requirements-ci-lock.txt",
}


def main() -> int:
    if sys.version_info[:2] != (3, 12):
        print(
            f"Use Python 3.12 (as CI and Docker do); this is {sys.version.split()[0]}.",
            file=sys.stderr,
        )
        return 1
    for source, lock in LOCKS.items():
        subprocess.run(
            [
                sys.executable,
                "-m",
                "piptools",
                "compile",
                "--quiet",
                "--generate-hashes",
                "--allow-unsafe",
                "--strip-extras",
                "--output-file",
                lock,
                source,
            ],
            cwd=ROOT,
            check=True,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
