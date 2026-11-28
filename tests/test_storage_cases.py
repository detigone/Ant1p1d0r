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
