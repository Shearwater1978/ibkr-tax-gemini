"""Static guards on the application code: encrypted storage only, known egress only."""

import ast
import re
import socket
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP_CODE = [ROOT / "main.py"]
for folder in ("src", "gui/backend", "tools"):
    APP_CODE += sorted((ROOT / folder).rglob("*.py"))

# Every outbound host the application may contact. Adding one is a reviewed change.
ALLOWED_HOSTS = {
    "api.nbp.pl",  # NBP exchange rates
    "query1.finance.yahoo.com",  # delayed prices in the portal
    "localhost",  # IBKR Client Portal Gateway, TWS / IB Gateway
    "127.0.0.1",
}
LOOPBACK = {"localhost", "127.0.0.1"}
URL = re.compile(r"https?://([A-Za-z0-9.\-]+)")
PLAIN_URL = re.compile(r"http://([A-Za-z0-9.\-]+)")


def _source(path):
    return path.read_text(encoding="utf-8")


def _imports(path):
    tree = ast.parse(_source(path), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module


@pytest.mark.parametrize("path", APP_CODE, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_plaintext_sqlite(path):
    # The database is opened through sqlcipher3 only (AGENTS.md, DOCS_SECURITY.md).
    modules = [m for m in _imports(path) if m.split(".")[0] == "sqlite3"]
    assert modules == []


def test_outbound_hosts_are_allow_listed():
    unexpected = {}
    for path in APP_CODE:
        for host in URL.findall(_source(path)):
            if host not in ALLOWED_HOSTS:
                unexpected.setdefault(host, []).append(str(path.relative_to(ROOT)))
    assert unexpected == {}


def test_external_hosts_use_https():
    plain = []
    for path in APP_CODE:
        for match in PLAIN_URL.finditer(_source(path)):
            if match.group(1) not in LOOPBACK:
                plain.append(f"{path.relative_to(ROOT)}: {match.group(0)}")
    assert plain == []


def test_tests_cannot_reach_the_internet():
    # tests/conftest.py blocks non-loopback connections for the whole suite.
    with pytest.raises(RuntimeError, match="network access"):
        socket.create_connection(("api.nbp.pl", 443), timeout=1)
