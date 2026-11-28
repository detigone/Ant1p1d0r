from fastapi.testclient import TestClient

from ant1p1d0r.api import app


def test_health_is_public():
    client = TestClient(app)
    assert client.get("/health").json()["status"] == "ok"


def test_api_rejects_missing_token():
    client = TestClient(app)
    assert client.get("/api/v1/statistics").status_code == 503


def test_readiness_checks_database(monkeypatch, tmp_path):
    from ant1p1d0r import api
    from ant1p1d0r.settings import Settings

    api.get_store.cache_clear()
    monkeypatch.setattr(api, "get_settings", lambda: Settings(
        database_path=tmp_path / "ready.sqlite3"
    ))
    api.get_store.cache_clear()
    assert TestClient(app).get("/ready").json() == {
        "status": "ready", "database": "ok"
    }
    api.get_store.cache_clear()


def test_policy_validation_auth_review_and_statistics(monkeypatch, tmp_path):
    from ant1p1d0r import api
    from ant1p1d0r.moderation.schemas import Action, ModerationResult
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
                         json={
                             "blocked_domains": ["example.com"],\n                             "allowed_domains": ["erlcrussia.com"],
                             "ignored_channels": [12],
                             "threat_review_threshold": 0.4,
                             "mention_flood_review_threshold": 0.75,
                         })
    assert valid.status_code == 200
    assert valid.json()["blocked_domains"] == ["example.com"]\n    assert valid.json()["allowed_domains"] == ["erlcrussia.com"]
    assert valid.json()["threat_review_threshold"] == 0.4
    assert valid.json()["mention_flood_review_threshold"] == 0.75

    store = api.get_store()
    store.save(ModerationResult(
        guild_id=1, channel_id=2, message_id=3, user_id=4,
        content_excerpt="test", score=0.7, action=Action.REVIEW,
    ))
    reviewed = client.post("/api/v1/cases/1/3/review", headers=headers,
                           json={"reviewer_id": 9, "decision": "dismissed", "note": "false positive"})
    assert reviewed.status_code == 200
    assert reviewed.json()["decision"] == "dismissed"
    assert client.get("/api/v1/cases/1/3", headers=headers).json()["review"]["note"] == "false positive"

    stats = client.get("/api/v1/statistics?guild_id=1", headers=headers).json()
    assert stats["reviews"] == {"dismissed": 1}
    assert stats["reviewed_cases"] == 1
    assert stats["dismissal_rate"] == 1.0
    assert client.get("/api/v1/guilds/1/actions", headers=headers).json()["items"][0]["action"] == "case_review"
    api.get_store.cache_clear()
