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
    advertisement = next(signal for signal in signals if signal.category is Category.ADVERTISEMENT)
    assert advertisement.score >= ModerationPolicy().advertisement_review_threshold


def test_single_external_link_is_reviewed_for_b9():
    result = RulesEngine().inspect("Visit https://unapproved.example")
    advertisement = next(signal for signal in result if signal.category is Category.ADVERTISEMENT)
    assert advertisement.score == 0.70


def test_bare_external_domain_is_reviewed_for_b9():
    result = RulesEngine().inspect("Visit unapproved.example for details")
    advertisement = next(signal for signal in result if signal.category is Category.ADVERTISEMENT)
    assert advertisement.score == 0.70


def test_bare_discord_invite_is_reviewed_for_b9():
    signals = RulesEngine().inspect("Join us: discord.gg/example")
    assert any(signal.category is Category.ADVERTISEMENT for signal in signals)


def test_project_allowlisted_domains_are_not_flagged_for_b9():
    policy = ModerationPolicy(allowed_domains=("erlcrussia.com",))
    assert not any(
        signal.category is Category.ADVERTISEMENT
        for signal in RulesEngine().inspect("Read https://wiki.erlcrussia.com/rules", policy)
    )


def test_mention_flood_detection():
    content = " ".join(f"<@{number}>" for number in range(10))
    signals = RulesEngine().inspect(content)
    assert any(signal.category is Category.MENTION_FLOOD for signal in signals)


def test_mass_mentions_are_detected_separately():
    signals = RulesEngine().inspect("@everyone please read the update")
    assert any(
        signal.category is Category.MENTION_FLOOD and "Mass mention" in signal.reason
        for signal in signals
    )


def test_severe_mention_flood_never_auto_deletes_under_client_profile():
    content = " ".join(f"<@{number}>" for number in range(30))
    policy = ModerationPolicy(auto_delete=True)
    signals = RulesEngine().inspect(content, policy)
    score = max(signal.score for signal in signals)
    hard_rule = any(signal.score >= 0.85 for signal in signals)
    assert policy.action_for_signals(signals, score, hard_rule=hard_rule) is Action.REVIEW


def test_repeated_char_detection_uses_high_bar():
    assert RulesEngine().inspect("a" * 15) == []
    assert any(signal.category is Category.FLOOD for signal in RulesEngine().inspect("a" * 25))


def test_normal_text_does_not_trigger_rules():
    assert RulesEngine().inspect("Hello, how are you?") == []
