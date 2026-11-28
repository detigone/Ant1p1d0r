from .normalize import normalize_text
from .schemas import Category, Signal


# Conservative lexical signals. These are indicators for review, not standalone proof.
TOXIC_TERMS = {
    "idiot", "moron", "шлюха", "дебил", "идиот", "тупой", "заткнись",
}
AD_TERMS = {"купить подписчиков", "заходи на мой сервер", "promo code", "реферальная ссылка"}


class LocalClassifier:
    """Small deterministic classifier; no network calls, API key, or external model."""

    def classify(self, content: str) -> list[Signal]:
        text = normalize_text(content)
        signals: list[Signal] = []

        if any(term in text for term in TOXIC_TERMS):
            signals.append(Signal(Category.TOXICITY, 0.48, "Potential insult or hostile wording", "local_lexicon"))

        if any(term in text for term in AD_TERMS):
            signals.append(Signal(Category.ADVERTISEMENT, 0.55, "Promotional phrase detected", "local_lexicon"))

        return signals
