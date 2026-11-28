import re
from urllib.parse import urlsplit

from .normalize import normalize_text
from .schemas import Category, Signal

URL_PATTERN = re.compile(
    r"(?:https?://|www\\.)[^\\s<>()]+|"
    r"(?<![@\\w.-])(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,}"
    r"(?::\\d{1,5})?(?:/[^\\s<>()]*)?",
    re.IGNORECASE,
)
TRAILING_URL_PUNCTUATION = ".,!?;:]}’”\"'"


def extract_domains(content: str) -> list[str]:
    """Extract unique HTTP, www, and bare hostnames without matching email domains."""
    domains = []
    for match in URL_PATTERN.findall(content):
        raw = match.rstrip(TRAILING_URL_PUNCTUATION)
        candidate = raw if "://" in raw else f"https://{raw}"
        try:
            host = (urlsplit(candidate).hostname or "").casefold().rstrip(".")
            if host:
                host = host.encode("idna").decode("ascii")
        except (ValueError, UnicodeError):
            continue
        if host.startswith("www."):
            host = host[4:]
        if host and host not in domains:
            domains.append(host)
    return domains


class LinkAnalyzer:
    def inspect(self, content: str, blocked_domains: tuple[str, ...] = ()) -> list[Signal]:
        blocked = {item.casefold().strip(".") for item in blocked_domains}
        signals = []
        for domain in extract_domains(normalize_text(content)):
            if any(domain == item or domain.endswith(f".{item}") for item in blocked):
                signals.append(Signal(Category.SUSPICIOUS_LINK, 0.88,
                                      f"Domain is on the server blocklist: {domain}", "link_rules"))
        return signals
