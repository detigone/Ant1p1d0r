from collections import defaultdict, deque
from time import monotonic

from .normalize import normalize_text
from .schemas import Category, Signal


class ContextAnalyzer:
    """Tracks short-lived message patterns by guild and user."""

    def __init__(self, window_seconds: float = 12.0, max_messages: int = 7):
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
        duplicates = sum(1 for _, previous in queue if normalized and previous == normalized)
        if duplicates:
            signals.append(Signal(Category.FLOOD, min(0.94, 0.68 + duplicates * 0.08),
                                  "Repeated identical message", "context"))
        if len(queue) >= self.max_messages:
            signals.append(Signal(Category.FLOOD, 0.78, "High message rate in short window", "context"))

        queue.append((now, normalized))
        return signals

    def forget(self, guild_id: int, user_id: int) -> None:
        self._messages.pop((guild_id, user_id), None)
