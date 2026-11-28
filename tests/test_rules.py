from ant1p1d0r.moderation.policy import ModerationPolicy
from ant1p1d0r.moderation.rules import RulesEngine
from ant1p1d0r.moderation.schemas import Action, Category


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


def test_severe_mention_flood_can_be_auto_deleted_only_after_opt_in():
    content = " ".join(f"<@{number}>" for number in range(30))
    policy = ModerationPolicy(auto_delete=True)
    signals = RulesEngine().inspect(content, policy)
    hard_rule = any(signal.score >= 0.85 for signal in signals)
    assert policy.action_for(max(signal.score for signal in signals), hard_rule=hard_rule) is Action.DELETE


def test_repeated_char_detection():
    signals = RulesEngine().inspect("a" * 20)
    assert any(signal.category is Category.FLOOD for signal in signals)


def test_normal_text_does_not_trigger_rules():
    assert RulesEngine().inspect("Hello, how are you?") == []
