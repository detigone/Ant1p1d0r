import re
from .normalize import normalize_text
from .schemas import Category, Signal


URL_RE = re.compile(r"https?://|www\.", re.IGNORECASE)
INVITE_RE = re.compile(r"(?:discord\.gg/|discord(?:app)?\.com/invite/)", re.IGNORECASE)


class RulesEngine:
    def __init__(self, *, max_urls: int = 3, max_mentions: int = 8, max_chars: int = 1800):
        self.max_urls = max_urls
        self.max_mentions = max_mentions
        self.max_chars = max_chars

    def inspect(self, content: str) -> list[Signal]:
        text = normalize_text(content)
        signals: list[Signal] = []
        urls = URL_RE.findall(text)
        mentions = re.findall(r"<@!?\d+>|<@&\d+>", content)

        if len(urls) > self.max_urls:
            signals.append(Signal(Category.SPAM, 0.62, "Unusually many URLs in one message", "rules"))
        if len(mentions) > self.max_mentions:
            signals.append(Signal(Category.MENTION_FLOOD, 0.82, "Mention count exceeds configured limit", "rules"))
        if len(content) > self.max_chars:
            signals.append(Signal(Category.SPAM, 0.35, "Message exceeds configured length", "rules"))
        if INVITE_RE.search(text):
            signals.append(Signal(Category.ADVERTISEMENT, 0.52, "Discord invite link detected", "rules"))

        return signals
