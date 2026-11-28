from fastapi.testclient import TestClient

from ant1p1d0r.api import app


def test_health_is_public():
    client = TestClient(app)
    assert client.get("/health").json()["status"] == "ok"


def test_api_rejects_missing_token():
    client = TestClient(app)
    assert client.get("/api/v1/statistics").status_code == 503


def test_policy_validation_and_auth(monkeypatch, tmp_path):
    from ant1p1d0r import api
    from ant1p1d0r.settings import Settings

    api.get_store.cache_clear()
    monkeypatch.setattr(api, "get_settings", lambda: Settings(
        api_token="test-secret", database_path=tmp_path / "api.sqlite3"
    ))
    api.get_store.cache_clear()
    client = TestClient(app)
    headers = {"Authorization": "Bearer test-secret"}
    assert client.get("/api/v1/guilds/1/policy", headers=headers).status_code == 200
    invalid = client.patch("/api/v1/guilds/1/policy", headers=headers,
                           json={"log_threshold": 0.9, "review_threshold": 0.5})
    assert invalid.status_code == 422
    valid = client.patch("/api/v1/guilds/1/policy", headers=headers,
                         json={"blocked_domains": ["example.com"], "ignored_channels": [12]})
    assert valid.status_code == 200
    assert valid.json()["blocked_domains"] == ["example.com"]
    api.get_store.cache_clear()
