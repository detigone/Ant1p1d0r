from ant1p1d0r.moderation.rules import RulesEngine
from ant1p1d0r.moderation.schemas import Category


def test_url_and_invite_detection():
    signals = RulesEngine().inspect(
        "Check https://one.example https://two.example https://three.example https://discord.gg/abc"
    )
    categories = {signal.category for signal in signals}
    assert Category.SPAM in categories
    assert Category.ADVERTISEMENT in categories


def test_mention_flood_detection():
    content = " ".join(f"<@{number}>" for number in range(10))
    signals = RulesEngine().inspect(content)
    assert any(signal.category is Category.MENTION_FLOOD for signal in signals)


def test_repeated_char_detection():
    signals = RulesEngine().inspect("a" * 20)
    assert any(signal.category is Category.FLOOD for signal in signals)


def test_normal_text_does_not_trigger_rules():
    assert RulesEngine().inspect("Hello, how are you?") == []
