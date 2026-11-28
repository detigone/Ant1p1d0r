from collections import defaultdict, deque
from time import monotonic

from .normalize import normalize_text
from .policy import ModerationPolicy
from .schemas import Category, Signal


class ContextAnalyzer:
    """Tracks short-lived per-user patterns by guild and user."""

    def __init__(self):
        self._messages: dict[tuple[int, int], deque[tuple[float, str]]] = defaultdict(deque)

    def inspect(self, guild_id: int, user_id: int, content: str,
                policy: ModerationPolicy | None = None) -> list[Signal]:
        policy = policy or ModerationPolicy()
        now = monotonic()
        key = (guild_id, user_id)
        queue = self._messages[key]
        max_window = max(policy.duplicate_window_seconds, policy.burst_window_seconds)
        while queue and now - queue[0][0] > max_window:
            queue.popleft()

        normalized = normalize_text(content)
        signals: list[Signal] = []
        duplicate_count = sum(
            1 for timestamp, previous in queue
            if now - timestamp <= policy.duplicate_window_seconds
            and normalized and previous == normalized
        )
        burst_count = sum(
            1 for timestamp, _ in queue
            if now - timestamp <= policy.burst_window_seconds
        )
        if duplicate_count >= policy.duplicate_limit:
            signals.append(Signal(Category.FLOOD, min(0.96, 0.72 + duplicate_count * 0.06),
                                  "Repeated identical message", "context"))
        if burst_count >= policy.burst_limit:
            signals.append(Signal(Category.FLOOD, 0.78, "High message rate in short window", "context"))

        queue.append((now, normalized))
        return signals

    def forget(self, guild_id: int, user_id: int) -> None:
        self._messages.pop((guild_id, user_id), None)
