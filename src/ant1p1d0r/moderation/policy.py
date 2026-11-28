from dataclasses import dataclass

from .schemas import Action


@dataclass(frozen=True, slots=True)
class ModerationPolicy:
    """Per-guild policy. Defaults are conservative and review-first."""

    log_threshold: float = 0.25
    review_threshold: float = 0.55
    delete_threshold: float = 0.92
    max_message_length: int = 1800
    max_urls: int = 3
    max_mentions: int = 8
    duplicate_window_seconds: float = 12.0
    duplicate_limit: int = 1
    burst_window_seconds: float = 8.0
    burst_limit: int = 7
    auto_delete: bool = False
    blocked_domains: tuple[str, ...] = ()
    ignored_channels: tuple[int, ...] = ()
    trusted_roles: tuple[int, ...] = ()

    def action_for(self, score: float, *, hard_rule: bool = False) -> Action:
        if hard_rule and self.auto_delete and score >= self.delete_threshold:
            return Action.DELETE
        if score >= self.review_threshold:
            return Action.REVIEW
        if score >= self.log_threshold:
            return Action.LOG
        return Action.IGNORE
