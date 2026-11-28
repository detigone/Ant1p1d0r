from dataclasses import replace

from ant1p1d0r.moderation.policy import ModerationPolicy
from ant1p1d0r.moderation.schemas import Action
from ant1p1d0r.storage import CaseStore


def test_policy_thresholds_are_ordered_by_default():
    policy = ModerationPolicy()
    assert policy.log_threshold < policy.review_threshold < policy.delete_threshold


def test_policy_action_is_review_first():
    policy = ModerationPolicy()
    assert policy.action_for(0.1) is Action.IGNORE
    assert policy.action_for(0.3) is Action.LOG
    assert policy.action_for(0.7) is Action.REVIEW


def test_delete_requires_hard_rule_and_opt_in():
    policy = replace(ModerationPolicy(), auto_delete=True)
    assert policy.action_for(0.99) is Action.REVIEW
    assert policy.action_for(0.99, hard_rule=True) is Action.DELETE


def test_guild_policy_roundtrip(tmp_path):
    store = CaseStore(tmp_path / "test.sqlite3")
    policy = replace(ModerationPolicy(), max_urls=5, auto_delete=True,
                     blocked_domains=("example.com",), ignored_channels=(44,))
    store.set_policy(123, policy)
    assert store.get_policy(123) == policy


def test_warning_count(tmp_path):
    store = CaseStore(tmp_path / "test.sqlite3")
    store.add_warning(1, 2, 3, "test")
    assert store.warning_count(1, 2) == 1
    assert store.warning_count(1, 9) == 0
