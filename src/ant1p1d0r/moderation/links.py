import re
from urllib.parse import urlsplit

from .normalize import normalize_text
from .schemas import Category, Signal

URL_PATTERN = re.compile(r"(?:https?://|www\\.)[^\\s<>()]+", re.IGNORECASE)


def extract_domains(content: str) -> list[str]:
    domains = []
    for raw in URL_PATTERN.findall(content):
        candidate = raw if "://" in raw else f"https://{raw}"
        try:
            host = (urlsplit(candidate).hostname or "").casefold().rstrip(".")
        except ValueError:
            continue
        if host and host not in domains:
            domains.append(host)
    return domains


class LinkAnalyzer:
    def __init__(self, blocked_domains: set[str] | None = None):
        self.blocked_domains = {item.casefold().lstrip(".") for item in (blocked_domains or set())}

    def inspect(self, content: str) -> list[Signal]:
        signals = []
        for domain in extract_domains(normalize_text(content)):
            if any(domain == blocked or domain.endswith(f".{blocked}")
                   for blocked in self.blocked_domains):
                signals.append(Signal(Category.SUSPICIOUS_LINK, 0.88,
                                      f"Domain is on the server blocklist: {domain}", "link_rules"))
        return signals
