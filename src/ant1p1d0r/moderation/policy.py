from dataclasses import dataclass

from .schemas import Action, Category, Signal


@dataclass(frozen=True, slots=True)
class ModerationPolicy:
    """Conservative ER:LC Russia Discord profile; review-first, never punitive by score alone."""

    log_threshold: float = 0.25
    review_threshold: float = 0.58
    delete_threshold: float = 0.99

    # Category-specific review thresholds. These are routing thresholds, not rule definitions.
    toxicity_review_threshold: float = 0.56
    threat_review_threshold: float = 0.45
    scam_review_threshold: float = 0.58
    spam_review_threshold: float = 0.70
    flood_review_threshold: float = 0.70
    mention_flood_review_threshold: float = 0.70
    advertisement_review_threshold: float = 0.68
    suspicious_link_review_threshold: float = 0.78
    caps_spam_review_threshold: float = 0.72

    # Message-shape limits are engineering safeguards, not limits stated by the rulebook.
    max_message_length: int = 1950
    max_urls: int = 2
    max_mentions: int = 4
    duplicate_window_seconds: float = 15.0
    duplicate_limit: int = 2
    burst_window_seconds: float = 10.0
    burst_limit: int = 8

    auto_delete: bool = False
    blocked_domains: tuple[str, ...] = ()
    # Project-owned domains and explicitly approved destinations are exempt from B-9 link review.
    allowed_domains: tuple[str, ...] = ()
    ignored_channels: tuple[int, ...] = ()
    trusted_roles: tuple[int, ...] = ()

    def review_threshold_for(self, category: Category) -> float:
        return {
            Category.TOXICITY: self.toxicity_review_threshold,
            Category.THREAT: self.threat_review_threshold,
            Category.SCAM: self.scam_review_threshold,
            Category.SPAM: self.spam_review_threshold,
            Category.FLOOD: self.flood_review_threshold,
            Category.MENTION_FLOOD: self.mention_flood_review_threshold,
            Category.ADVERTISEMENT: self.advertisement_review_threshold,
            Category.SUSPICIOUS_LINK: self.suspicious_link_review_threshold,
            Category.CAPS_SPAM: self.caps_spam_review_threshold,
        }[category]

    def action_for(self, score: float, *, hard_rule: bool = False) -> Action:
        if hard_rule and self.auto_delete and score >= self.delete_threshold:
            return Action.DELETE
        if score >= self.review_threshold:
            return Action.REVIEW
        if score >= self.log_threshold:
            return Action.LOG
        return Action.IGNORE

    def action_for_signals(
        self, signals: list[Signal], score: float, *, hard_rule: bool = False
    ) -> Action:
        if hard_rule and self.auto_delete and score >= self.delete_threshold:
            return Action.DELETE
        if any(signal.score >= self.review_threshold_for(signal.category) for signal in signals):
            return Action.REVIEW
        # The global review threshold is reserved for corroboration across distinct
        # categories; one weak signal must respect its category-specific threshold.
        categories = {signal.category for signal in signals}
        if len(categories) >= 2 and score >= self.review_threshold:
            return Action.REVIEW
        if score >= self.log_threshold:
            return Action.LOG
        return Action.IGNORE
