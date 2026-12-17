import socket

import pytest

_LOOPBACK = {"localhost", "127.0.0.1", "::1"}
_real_getaddrinfo = socket.getaddrinfo
_real_connect = socket.socket.connect


def _host(address):
    # AF_INET/AF_INET6 give (host, port, ...); AF_UNIX gives a path.
    return address[0] if isinstance(address, tuple) else None


def _guard(host):
    if host is not None and str(host) not in _LOOPBACK:
        raise RuntimeError(f"Tests must not use network access ({host}); mock it.")


def _guarded_getaddrinfo(host, *args, **kwargs):
    _guard(host)
    return _real_getaddrinfo(host, *args, **kwargs)


def _guarded_connect(self, address):
    _guard(_host(address))
    return _real_connect(self, address)


@pytest.fixture(autouse=True)
def no_internet(monkeypatch):
    """Block every connection that leaves the machine (AGENTS.md: mock NBP/IBKR)."""
    monkeypatch.setattr(socket, "getaddrinfo", _guarded_getaddrinfo)
    monkeypatch.setattr(socket.socket, "connect", _guarded_connect)


@pytest.fixture(autouse=True)
def isolated_database(monkeypatch, tmp_path):
    """Never let a test reach the real database configured in .env.

    Tests that need a database set their own path on top of this one; any
    other accidental DBConnector() opens an empty temporary database instead.
    """
    import src.db_connector as db_connector

    monkeypatch.setattr(db_connector, "DB_PATH", str(tmp_path / "isolated.db"))
    monkeypatch.setattr(db_connector, "DB_KEY", "isolated-test-key")
