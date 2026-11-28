from datetime import UTC, datetime, timedelta

from ant1p1d0r.moderation.schemas import Action, ModerationResult
from ant1p1d0r.storage import CaseStore


def test_case_roundtrip_and_lookup(tmp_path):
    store = CaseStore(tmp_path / "cases.sqlite3")
    result = ModerationResult(
        guild_id=1, channel_id=2, message_id=3, user_id=4,
        content_excerpt="test", score=0.6, action=Action.REVIEW,
    )
    store.save(result)
    assert store.get_case(3, 1)["message_id"] == 3
    assert store.get_case(3, 999) is None


def test_action_log_accepts_metadata(tmp_path):
    store = CaseStore(tmp_path / "cases.sqlite3")
    store.log_action(1, 2, 3, "warning", "test", {"warning_id": 7})
    action = store.list_actions(1)[0]
    assert action["metadata"]["warning_id"] == 7


def test_retention_prunes_only_records_older_than_cutoff(tmp_path):
    store = CaseStore(tmp_path / "cases.sqlite3")
    old = (datetime.now(UTC) - timedelta(days=300)).isoformat()
    recent = datetime.now(UTC).isoformat()
    store.save(ModerationResult(
        guild_id=1, channel_id=2, message_id=10, user_id=3,
        content_excerpt="old", score=0.7, action=Action.REVIEW, created_at=old,
    ))
    store.save(ModerationResult(
        guild_id=1, channel_id=2, message_id=11, user_id=3,
        content_excerpt="new", score=0.7, action=Action.REVIEW, created_at=recent,
    ))
    store.review_case(1, 10, 5, "confirmed", "old review")
    store.review_case(1, 11, 5, "confirmed", "new review")
    cutoff = (datetime.now(UTC) - timedelta(days=180)).isoformat()
    counts = store.prune_before(cutoff)
    assert counts["cases"] == 1
    assert counts["reviews"] == 1
    assert store.get_case(10, 1) is None
    assert store.get_case_review(1, 11)["decision"] == "confirmed"
