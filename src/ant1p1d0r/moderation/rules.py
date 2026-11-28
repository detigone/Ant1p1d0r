import re

from .links import extract_domains
from .normalize import normalize_text
from .policy import ModerationPolicy
from .schemas import Category, Signal


URL_RE = re.compile(r"(?:https?://|www\.)", re.IGNORECASE)
INVITE_RE = re.compile(r"(?:discord\.gg/|discord(?:app)?\.com/invite/)", re.IGNORECASE)
REPEATED_CHAR_RE = re.compile(r"(.)\1{19,}", re.IGNORECASE)
MENTION_RE = re.compile(r"<@!?([0-9]+)>|<@&([0-9]+)>|@(everyone|here)\b", re.IGNORECASE)


def _domain_allowed(domain: str, allowed_domains: tuple[str, ...]) -> bool:
    normalized = domain.casefold().strip(".")
    return any(
        normalized == allowed.casefold().strip(".")
        or normalized.endswith(f".{allowed.casefold().strip('.')}")
        for allowed in allowed_domains
    )


class RulesEngine:
    def inspect(self, content: str, policy: ModerationPolicy | None = None) -> list[Signal]:
        policy = policy or ModerationPolicy()
        normalized = normalize_text(content)
        signals: list[Signal] = []
        url_count = len(URL_RE.findall(normalized))
        mention_count = len(MENTION_RE.findall(content))
        has_mass_mention = bool(re.search(r"@(everyone|here)\b", content, re.IGNORECASE))

        # B-9 prohibits promotion/direction to external resources. Since intent is
        # difficult to infer reliably, unknown external destinations go to review.
        external_domains = [
            domain for domain in extract_domains(content)
            if not _domain_allowed(domain, policy.allowed_domains)
        ]
        invite_detected = bool(INVITE_RE.search(normalized))
        if external_domains or invite_detected:
            reason = (
                "Discord invite detected; verify whether the channel permits it"
                if INVITE_RE.search(normalized)
                else "External resource detected; verify B-9 and project allowlist"
            )
            signals.append(Signal(Category.ADVERTISEMENT, 0.70, reason, "rules"))

        if url_count > policy.max_urls:
            severity = 0.82 if url_count > policy.max_urls * 2 else 0.66
            signals.append(Signal(Category.SPAM, severity, "URL count exceeds server limit", "rules"))
        if mention_count > policy.max_mentions:
            severity = 0.90 if mention_count > policy.max_mentions * 2 else 0.68
            signals.append(Signal(Category.MENTION_FLOOD, severity,
                                  "Mention count exceeds server limit", "rules"))
        if has_mass_mention:
            signals.append(Signal(
                Category.MENTION_FLOOD, 0.88,
                "Mass mention (@everyone/@here) requires moderator review", "rules",
            ))
        if len(content) > policy.max_message_length:
            signals.append(Signal(
                Category.SPAM, 0.30,
                "Unusually long message; length alone is not an enforcement reason", "rules",
            ))
        if REPEATED_CHAR_RE.search(content):
            signals.append(Signal(
                Category.FLOOD, 0.52,
                "Excessive repeated characters; inspect message context", "rules",
            ))
        return signals
