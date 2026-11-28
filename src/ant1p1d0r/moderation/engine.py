from .classifier import LocalClassifier
from .context import ContextAnalyzer
from .rules import RulesEngine
from .schemas import Action, ModerationResult


class ModerationEngine:
    def __init__(self):
        self.rules = RulesEngine()
        self.classifier = LocalClassifier()
        self.context = ContextAnalyzer()

    def analyze(
        self, *, guild_id: int, channel_id: int, message_id: int, user_id: int, content: str
    ) -> ModerationResult:
        signals = [
            *self.rules.inspect(content),
            *self.classifier.classify(content),
            *self.context.inspect(guild_id, user_id, content),
        ]
        # Combine independent signals with a capped additive score.
        score = min(1.0, sum(signal.score for signal in signals))
        if score >= 0.80:
            action = Action.REVIEW
        elif score >= 0.55:
            action = Action.REVIEW
        elif score >= 0.30:
            action = Action.LOG
        else:
            action = Action.IGNORE

        return ModerationResult(
            guild_id=guild_id,
            channel_id=channel_id,
            message_id=message_id,
            user_id=user_id,
            content_excerpt=content[:500],
            score=round(score, 3),
            action=action,
            signals=signals,
        )
