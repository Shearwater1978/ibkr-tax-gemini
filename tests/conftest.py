import pytest


@pytest.fixture(autouse=True)
def isolated_database(monkeypatch, tmp_path):
    """Never let a test reach the real database configured in .env.

    Tests that need a database set their own path on top of this one; any
    other accidental DBConnector() opens an empty temporary database instead.
    """
    import src.db_connector as db_connector

    monkeypatch.setattr(db_connector, "DB_PATH", str(tmp_path / "isolated.db"))
    monkeypatch.setattr(db_connector, "DB_KEY", "isolated-test-key")
