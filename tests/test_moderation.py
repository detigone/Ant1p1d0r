from ant1p1d0r.moderation.engine import ModerationEngine
from ant1p1d0r.moderation.schemas import Action


def test_clean_message_is_ignored():
    result = ModerationEngine().analyze(
        guild_id=1, channel_id=2, message_id=3, user_id=4, content="Hello everyone!"
    )
    assert result.action is Action.IGNORE
    assert result.score == 0


def test_repeated_message_is_flagged():
    engine = ModerationEngine()
    kwargs = {"guild_id": 1, "channel_id": 2, "user_id": 4, "content": "same message"}
    engine.analyze(message_id=3, **kwargs)
    engine.analyze(message_id=4, **kwargs)
    result = engine.analyze(message_id=5, **kwargs)
    assert result.score > 0
    assert any(signal.source == "context" for signal in result.signals)


def test_many_mentions_are_flagged():
    result = ModerationEngine().analyze(
        guild_id=1, channel_id=2, message_id=3, user_id=4,
        content=" ".join(f"<@{number}>" for number in range(10)),
    )
    assert result.score > 0
