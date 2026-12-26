"""Unit tests for OpenBench AI reusable metric registry."""
import pytest
from packages.metrics.registry import (
    compute_accuracy,
    compute_bleu,
    compute_exact_match,
    compute_metrics_for_task,
    compute_pass_at_k,
    compute_rouge_l,
    compute_semantic_similarity,
    compute_token_f1_prf,
    list_metrics,
)


def test_exact_match_and_accuracy_normalization():
    preds = ["The Paris.", "42", "Mars"]
    refs = ["paris", "42", "jupiter"]
    assert compute_exact_match(preds, refs) == pytest.approx(2 / 3, rel=1e-4)
    assert compute_accuracy(preds, refs) == pytest.approx(2 / 3, rel=1e-4)


def test_token_f1_prf():
    p, r, f1 = compute_token_f1_prf(["quick brown fox"], ["quick brown dog"])
    assert p == pytest.approx(2 / 3, rel=1e-4)
    assert r == pytest.approx(2 / 3, rel=1e-4)
    assert f1 == pytest.approx(2 / 3, rel=1e-4)


def test_rouge_l_and_bleu_and_similarity():
    preds = ["open source evaluation platform for language models"]
    refs = ["open source evaluation platform for language models"]
    assert compute_rouge_l(preds, refs) == 1.0
    assert compute_bleu(preds, refs) > 0.9
    assert compute_semantic_similarity(preds, refs) == pytest.approx(1.0, rel=1e-6)


def test_pass_at_k_bounds():
    assert compute_pass_at_k(n=10, c=10, k=1) == 1.0
    assert compute_pass_at_k(n=10, c=0, k=1) == 0.0
    assert 0.0 < compute_pass_at_k(n=10, c=3, k=2) < 1.0


def test_incompatible_metric_rejected():
    with pytest.raises(ValueError, match="incompatible"):
        compute_metrics_for_task(
            task="math_reasoning",
            predictions=["42"],
            references=["42"],
            selected_metrics=["pass_at_1"],
        )


def test_registry_has_metadata():
    metrics = list_metrics()
    assert len(metrics) >= 10
    assert all("definition" in m and "limitations" in m for m in metrics)
