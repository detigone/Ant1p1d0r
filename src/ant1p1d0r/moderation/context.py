from collections import defaultdict, deque
from time import monotonic

from .normalize import normalize_text
from .schemas import Category, Signal


class ContextAnalyzer:
    """Tracks short-lived per-user message patterns in memory."""

    def __init__(self, window_seconds: float = 12.0, max_messages: int = 6):
        self.window_seconds = window_seconds
        self.max_messages = max_messages
        self._messages: dict[tuple[int, int], deque[tuple[float, str]]] = defaultdict(deque)

    def inspect(self, guild_id: int, user_id: int, content: str) -> list[Signal]:
        now = monotonic()
        key = (guild_id, user_id)
        queue = self._messages[key]
        while queue and now - queue[0][0] > self.window_seconds:
            queue.popleft()

        normalized = normalize_text(content)
        signals: list[Signal] = []
        if normalized and any(previous == normalized for _, previous in queue):
            signals.append(Signal(Category.FLOOD, 0.78, "Repeated message within a short time window", "context"))
        if len(queue) >= self.max_messages:
            signals.append(Signal(Category.FLOOD, 0.66, "High message rate within the context window", "context"))

        queue.append((now, normalized))
        return signals
