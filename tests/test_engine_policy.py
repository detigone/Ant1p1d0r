from ant1p1d0r.moderation.engine import ModerationEngine
from ant1p1d0r.moderation.policy import ModerationPolicy
from ant1p1d0r.moderation.schemas import Action


def test_engine_uses_guild_blocked_domain_policy():
    engine = ModerationEngine()
    result = engine.analyze(
        guild_id=7, channel_id=2, message_id=3, user_id=4,
        content="visit https://bad.example/path",
        policy=ModerationPolicy(blocked_domains=("bad.example",)),
    )
    assert any(signal.source == "link_rules" for signal in result.signals)
    assert result.action is Action.REVIEW


def test_ignored_channel_does_not_change_engine_result_contract():
    result = ModerationEngine().analyze(
        guild_id=7, channel_id=2, message_id=3, user_id=4, content="ordinary message"
    )
    assert result.action is Action.IGNORE
