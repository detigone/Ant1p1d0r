from concurrent.futures import ThreadPoolExecutor

from ant1p1d0r.moderation.context import ContextAnalyzer
from ant1p1d0r.moderation.policy import ModerationPolicy
from ant1p1d0r.moderation.schemas import Category


def test_duplicate_detection_is_scoped_to_guild_and_user():
    analyzer = ContextAnalyzer()
    first = analyzer.inspect(1, 10, "same")
    second = analyzer.inspect(1, 10, "same")
    third = analyzer.inspect(1, 10, "same")
    other_member = analyzer.inspect(1, 11, "same")
    other_guild = analyzer.inspect(2, 10, "same")
    assert first == []
    assert second == []
    assert any(item.category is Category.FLOOD for item in third)
    assert other_member == []
    assert other_guild == []


def test_burst_detection_uses_per_guild_policy():
    analyzer = ContextAnalyzer()
    policy = ModerationPolicy(burst_limit=2, burst_window_seconds=20)
    analyzer.inspect(1, 10, "first", policy)
    result = analyzer.inspect(1, 10, "second", policy)
    assert any(item.category is Category.FLOOD for item in result)


def test_context_state_is_bounded():
    analyzer = ContextAnalyzer(max_tracked_users=2)
    analyzer.inspect(1, 1, "one")
    analyzer.inspect(1, 2, "two")
    analyzer.inspect(1, 3, "three")
    assert len(analyzer._messages) == 2
    assert (1, 1) not in analyzer._messages


def test_context_updates_are_safe_under_concurrent_analysis():
    analyzer = ContextAnalyzer()
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(
            lambda index: analyzer.inspect(1, 10, f"message {index}"),
            range(500),
        ))
    assert len(analyzer._messages[(1, 10)]) == 500
    assert all(isinstance(result, list) for result in results)
