from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class Category(StrEnum):
    SPAM = "spam"
    FLOOD = "flood"
    TOXICITY = "toxicity"
    THREAT = "threat"
    SCAM = "scam"
    CAPS_SPAM = "caps_spam"
    ADVERTISEMENT = "advertisement"
    SUSPICIOUS_LINK = "suspicious_link"
    MENTION_FLOOD = "mention_flood"


class Action(StrEnum):
    IGNORE = "ignore"
    LOG = "log"
    REVIEW = "review"
    WARN = "warn"
    DELETE = "delete"
    TIMEOUT = "timeout"


@dataclass(slots=True)
class Signal:
    category: Category
    score: float
    reason: str
    source: str


@dataclass(slots=True)
class ModerationResult:
    guild_id: int
    channel_id: int
    message_id: int
    user_id: int
    content_excerpt: str
    score: float
    action: Action
    signals: list[Signal] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["action"] = self.action.value
        data["signals"] = [
            {**asdict(signal), "category": signal.category.value}
            for signal in self.signals
        ]
        return data
