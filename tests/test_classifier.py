import pytest

np = pytest.importorskip("numpy")

from ant1p1d0r.moderation.classifier import convert_model_output


def test_multiclass_logits_become_softmax_probabilities():
    values = convert_model_output([2.0, 1.0, 0.0], "multiclass")
    assert float(values.sum()) == pytest.approx(1.0)
    assert values[0] > values[1] > values[2]


def test_multilabel_logits_use_independent_sigmoid():
    values = convert_model_output([0.0, 2.0], "multilabel")
    assert values[0] == pytest.approx(0.5)
    assert values[1] > 0.8


def test_probability_output_is_preserved():
    values = convert_model_output([0.1, 0.8, 0.1], "auto")
    assert list(values) == pytest.approx([0.1, 0.8, 0.1])
