from .classifier import LocalClassifier
from .context import ContextAnalyzer
from .links import LinkAnalyzer
from .policy import ModerationPolicy
from .rules import RulesEngine
from .schemas import ModerationResult


class ModerationEngine:
    def __init__(self, classifier: LocalClassifier | None = None,
                 context: ContextAnalyzer | None = None):
        self.rules = RulesEngine()
        self.classifier = classifier or LocalClassifier()
        self.context = context or ContextAnalyzer()
        self.links = LinkAnalyzer()

    @staticmethod
    def _combine(signals):
        if not signals:
            return 0.0
        strongest = max(signal.score for signal in signals)
        corroboration = min(0.18, max(0, len(signals) - 1) * 0.06)
        return min(1.0, strongest + corroboration)

    def analyze(self, *, guild_id: int, channel_id: int, message_id: int,
                user_id: int, content: str,
                policy: ModerationPolicy | None = None) -> ModerationResult:
        policy = policy or ModerationPolicy()
        signals = [
            *self.rules.inspect(content, policy),
            *self.classifier.classify(content),
            *self.context.inspect(guild_id, user_id, content, policy),
            *self.links.inspect(content, policy.blocked_domains),
        ]
        score = round(self._combine(signals), 3)
        hard_rule = any(signal.source in {"rules", "link_rules"} and signal.score >= 0.85
                        for signal in signals)
        action = policy.action_for_signals(signals, score, hard_rule=hard_rule)
        return ModerationResult(
            guild_id=guild_id, channel_id=channel_id, message_id=message_id,
            user_id=user_id, content_excerpt=content[:500], score=score,
            action=action, signals=signals,
        )
