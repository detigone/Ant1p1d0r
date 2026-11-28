from collections import OrderedDict, deque
from threading import RLock
from time import monotonic

from .normalize import normalize_text
from .policy import ModerationPolicy
from .schemas import Category, Signal


class ContextAnalyzer:
    """Bounded, thread-safe short-lived per-user message history."""

    def __init__(self, max_tracked_users: int = 50_000):
        self.max_tracked_users = max(1, max_tracked_users)
        self._messages: OrderedDict[tuple[int, int], deque[tuple[float, str]]] = OrderedDict()
        self._lock = RLock()

    def inspect(self, guild_id: int, user_id: int, content: str,
                policy: ModerationPolicy | None = None) -> list[Signal]:
        policy = policy or ModerationPolicy()
        now = monotonic()
        key = (guild_id, user_id)
        normalized = normalize_text(content)

        # The bot analyzes messages in worker threads. Keep each history update atomic
        # so concurrent messages cannot corrupt the LRU or bypass flood counters.
        with self._lock:
            queue = self._messages.get(key)
            if queue is None:
                queue = deque()
                self._messages[key] = queue
                if len(self._messages) > self.max_tracked_users:
                    self._messages.popitem(last=False)
            else:
                self._messages.move_to_end(key)

            max_window = max(policy.duplicate_window_seconds, policy.burst_window_seconds)
            while queue and now - queue[0][0] > max_window:
                queue.popleft()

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
                signals.append(Signal(
                    Category.FLOOD, min(0.96, 0.72 + duplicate_count * 0.06),
                    "Repeated identical message", "context",
                ))
            if burst_count + 1 >= policy.burst_limit:
                signals.append(Signal(
                    Category.FLOOD, 0.78, "High message rate in short window", "context",
                ))

            queue.append((now, normalized))
            return signals

    def forget(self, guild_id: int, user_id: int) -> None:
        with self._lock:
            self._messages.pop((guild_id, user_id), None)
