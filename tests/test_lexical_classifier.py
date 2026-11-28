from ant1p1d0r.moderation.classifier import LocalClassifier
from ant1p1d0r.moderation.schemas import Category


def test_direct_threat_phrase_is_flagged_for_review():
    signals = LocalClassifier().classify("Я тебя найду")
    assert any(signal.category is Category.THREAT for signal in signals)


def test_common_credential_scam_phrase_is_flagged():
    signals = LocalClassifier().classify("Скинь код из смс")
    assert any(signal.category is Category.SCAM for signal in signals)


def test_caps_spam_requires_long_text():
    classifier = LocalClassifier()
    assert any(signal.category is Category.CAPS_SPAM
               for signal in classifier.classify("ЭТО ОЧЕНЬ ДЛИННОЕ СООБЩЕНИЕ КАПСОМ " * 2))
    assert not any(signal.category is Category.CAPS_SPAM
                   for signal in classifier.classify("ДА"))
