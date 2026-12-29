"""Tests for the pancake_poc package. No network, no database."""
import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "implementation"))


@pytest.fixture
def poc_env(monkeypatch):
    for name in ("TERRAPIPE_SECRET", "OPENAI_API_KEY", "TEST_GEOID"):
        monkeypatch.setenv(name, "test")
    for name in ("PANCAKE_DB_NAME", "PANCAKE_DB_USER", "PANCAKE_DB_PASS", "PANCAKE_DB_HOST", "TAP_HTTP_TIMEOUT"):
        monkeypatch.setenv(name, "")  # as in a copied .env.sample


def test_blank_env_values_use_the_defaults(poc_env):
    import pancake_poc.config as config

    settings = importlib.reload(config).settings
    assert (settings.pancake_db_name, settings.db_user, settings.db_host) == ("pancake_poc", "pancake_user", "localhost")
    assert settings.tap_http_timeout == 30


def test_tap_client_keeps_to_the_date_range_and_dates_the_bite(poc_env, monkeypatch):
    from pancake_poc import tap_client
    from pancake_poc.bite import BITE

    class Response:
        status_code = 200

        def json(self):
            return {"dates": ["2019-01-05", "2024-10-07", "2024-11-02"]}

    monkeypatch.setattr(tap_client.requests, "get", lambda *args, **kwargs: Response())
    client = tap_client.TAPClient()
    assert client.get_sirup_dates("field-1", "2024-10-01", "2024-10-31") == ["2024-10-07"]

    monkeypatch.setattr(client, "get_sirup_ndvi", lambda geoid, date: {"ndvi_img": {"features": []}})
    bite = client.sirup_to_bite("field-1", "2024-10-07")
    assert bite["Header"]["timestamp"] == "2024-10-07T00:00:00Z"
    assert BITE.validate(bite)
