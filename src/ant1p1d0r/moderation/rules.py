import re

from .normalize import normalize_text
from .policy import ModerationPolicy
from .schemas import Category, Signal


URL_RE = re.compile(r"(?:https?://|www\.)", re.IGNORECASE)
INVITE_RE = re.compile(r"(?:discord\.gg/|discord(?:app)?\.com/invite/)", re.IGNORECASE)
REPEATED_CHAR_RE = re.compile(r"(.)\1{11,}", re.IGNORECASE)
MENTION_RE = re.compile(r"<@!?\d+>|<@&\d+>")


class RulesEngine:
    def inspect(self, content: str, policy: ModerationPolicy | None = None) -> list[Signal]:
        policy = policy or ModerationPolicy()
        normalized = normalize_text(content)
        signals: list[Signal] = []
        url_count = len(URL_RE.findall(normalized))
        mention_count = len(MENTION_RE.findall(content))

        if url_count > policy.max_urls:
            severity = 0.94 if url_count > max(1, policy.max_urls * 2) else 0.76
            signals.append(Signal(Category.SPAM, severity, "URL count exceeds server limit", "rules"))
        if mention_count > policy.max_mentions:
            severity = 0.96 if mention_count > max(1, policy.max_mentions * 2) else 0.86
            signals.append(Signal(Category.MENTION_FLOOD, severity,
                                  "Mention count exceeds server limit", "rules"))
        if len(content) > policy.max_message_length:
            signals.append(Signal(Category.SPAM, 0.42, "Message exceeds configured length", "rules"))
        if INVITE_RE.search(normalized):
            signals.append(Signal(Category.ADVERTISEMENT, 0.58, "Discord invite detected", "rules"))
        if REPEATED_CHAR_RE.search(normalized):
            signals.append(Signal(Category.FLOOD, 0.50, "Excessive repeated characters", "rules"))
        return signals
