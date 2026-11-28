import logging
from pathlib import Path

from .normalize import normalize_text
from .schemas import Category, Signal

log = logging.getLogger(__name__)

TOXIC_TERMS = {"idiot", "moron", "шлюха", "дебил", "идиот", "тупой", "заткнись"}
AD_TERMS = {"купить подписчиков", "заходи на мой сервер", "promo code", "реферальная ссылка"}
THREAT_PHRASES = {"убью тебя", "я тебя найду", "тебе конец", "пожалеешь что родился"}
SCAM_PHRASES = {
    "скинь код из смс", "отправь код подтверждения", "введи пароль для проверки",
    "переведи деньги для получения", "вы выиграли приз", "подтверди аккаунт по ссылке",
}
LABEL_CATEGORIES = {
    "spam": Category.SPAM,
    "toxic": Category.TOXICITY,
    "toxicity": Category.TOXICITY,
    "insult": Category.TOXICITY,
    "obscenity": Category.TOXICITY,
    "dangerous": Category.TOXICITY,
    "threat": Category.THREAT,
    "scam": Category.SCAM,
    "advertisement": Category.ADVERTISEMENT,
    "ad": Category.ADVERTISEMENT,
}


def convert_model_output(values, mode: str = "auto"):
    """Convert ONNX output to probabilities for multiclass or multilabel heads."""
    import numpy as np

    scores = np.asarray(values, dtype=float).reshape(-1)
    if not scores.size:
        return scores
    if mode == "probabilities" or (
        mode == "auto" and np.all(scores >= 0) and np.all(scores <= 1)
        and np.isclose(float(scores.sum()), 1.0, atol=0.03)
    ):
        return scores
    if mode == "multilabel":
        return 1.0 / (1.0 + np.exp(-np.clip(scores, -40, 40)))
    shifted = scores - scores.max()
    exp = np.exp(shifted)
    return exp / exp.sum()


class OnnxTextClassifier:
    """Optional offline ONNX text classifier; model and tokenizer files stay on the host."""

    def __init__(self, model_path: Path, tokenizer_path: Path, labels: list[str],
                 threshold: float = 0.72, max_length: int = 256,
                 output_mode: str = "auto"):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.np = np
        self.tokenizer = Tokenizer.from_file(str(tokenizer_path))
        self.session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        self.labels = [label.strip().casefold() for label in labels]
        self.threshold = threshold
        self.max_length = max_length
        self.output_mode = output_mode
        self.input_names = {item.name for item in self.session.get_inputs()}
        self.pad_id = self.tokenizer.token_to_id("[PAD]")
        if self.pad_id is None:
            self.pad_id = 0
        required = {"input_ids", "attention_mask"}
        missing = required - self.input_names
        if missing:
            raise ValueError(f"ONNX model is missing required inputs: {sorted(missing)}")

    def predict_scores(self, content: str) -> dict[str, float]:
        encoded = self.tokenizer.encode(content)
        ids = encoded.ids[:self.max_length]
        mask = [1] * len(ids)
        padding = self.max_length - len(ids)
        ids += [self.pad_id] * padding
        mask += [0] * padding
        inputs = {
            "input_ids": self.np.asarray([ids], dtype=self.np.int64),
            "attention_mask": self.np.asarray([mask], dtype=self.np.int64),
        }
        if "token_type_ids" in self.input_names:
            inputs["token_type_ids"] = self.np.zeros((1, self.max_length), dtype=self.np.int64)

        outputs = self.session.run(None, {key: value for key, value in inputs.items()
                                          if key in self.input_names})
        if not outputs:
            raise ValueError("ONNX model returned no outputs")
        scores = convert_model_output(outputs[0], self.output_mode)
        if len(scores) != len(self.labels):
            raise ValueError(
                f"Model returned {len(scores)} scores for {len(self.labels)} configured labels"
            )
        return {label: float(score) for label, score in zip(self.labels, scores, strict=True)}

    def classify(self, content: str) -> list[Signal]:
        signals = []
        for label, score in self.predict_scores(content).items():
            category = LABEL_CATEGORIES.get(label)
            if category is not None and score >= self.threshold:
                signals.append(Signal(
                    category, min(0.95, score),
                    f"Local ONNX classifier predicted {label} ({score:.2f})",
                    "onnx",
                ))
        return signals


class LocalClassifier:
    """Offline hybrid classifier: optional ONNX model plus deterministic lexical fallback."""

    def __init__(self):
        self.model = None
        try:
            from ..settings import get_settings
            settings = get_settings()
            model_path = settings.local_model_path
            tokenizer_path = settings.local_tokenizer_path
            if model_path and tokenizer_path:
                if model_path.is_file() and tokenizer_path.is_file():
                    self.model = OnnxTextClassifier(
                        model_path, tokenizer_path, settings.model_labels.split(","),
                        settings.model_threshold, settings.model_max_length,
                        settings.model_output_mode,
                    )
                    log.info("Loaded local ONNX moderation model: %s", model_path.name)
                else:
                    log.warning(
                        "Local model is configured but files are missing; lexical fallback is active"
                    )
        except Exception:
            log.exception("Could not load local ONNX model; using lexical classifier")

    def classify(self, content: str) -> list[Signal]:
        signals: list[Signal] = []
        if self.model is not None:
            try:
                signals.extend(self.model.classify(content))
            except Exception:
                log.exception("Local ONNX inference failed; lexical fallback remains active")

        text = normalize_text(content)
        if any(term in text for term in TOXIC_TERMS):
            signals.append(Signal(Category.TOXICITY, 0.48,
                                  "Potential insult or hostile wording", "local_lexicon"))
        if any(term in text for term in AD_TERMS):
            signals.append(Signal(Category.ADVERTISEMENT, 0.55,
                                  "Promotional phrase detected", "local_lexicon"))
        if any(phrase in text for phrase in THREAT_PHRASES):
            signals.append(Signal(Category.THREAT, 0.82,
                                  "Potential direct threat phrase", "local_lexicon"))
        if any(phrase in text for phrase in SCAM_PHRASES):
            signals.append(Signal(Category.SCAM, 0.68,
                                  "Potential credential or payment scam wording", "local_lexicon"))

        letters = [char for char in content if char.isalpha()]
        if len(letters) >= 30:
            uppercase_ratio = sum(char.isupper() for char in letters) / len(letters)
            if uppercase_ratio >= 0.88:
                signals.append(Signal(Category.CAPS_SPAM, 0.46,
                                      "Unusually high uppercase ratio", "local_lexicon"))
        return signals
