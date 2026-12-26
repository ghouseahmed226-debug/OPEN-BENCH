"""Unit tests for Reproducibility Passports and statistical confidence intervals."""
from importlib import import_module

_passport = import_module("packages.evaluation-core.passport")
_stats = import_module("packages.evaluation-core.stats")

build_reproducibility_passport = _passport.build_reproducibility_passport
verify_passport = _passport.verify_passport
wilson_confidence_interval = _stats.wilson_confidence_interval
bootstrap_mean_ci = _stats.bootstrap_mean_ci


def test_passport_integrity_and_tamper_detection():
    p = build_reproducibility_passport(
        evaluation_id="eval-001",
        model_repo="HuggingFaceTB/SmolLM2-360M-Instruct",
        model_revision="main",
        dataset_repo="general-reasoning-mini",
        dataset_revision="1.0.0",
        benchmark_version="1.0.0",
        execution_mode="simulated_demo",
        generation_params={"temperature": 0.0, "max_tokens": 64},
        random_seed=42,
        metrics={"accuracy": 0.75},
        sample_count=12,
        execution_status="completed",
    )
    assert verify_passport(p)["valid"] is True

    tampered = dict(p)
    tampered["metrics"] = {"accuracy": 0.99}
    assert verify_passport(tampered)["valid"] is False


def test_wilson_and_bootstrap_ci():
    ci = wilson_confidence_interval(successes=8, total=10)
    assert ci is not None
    assert 0.0 <= ci["lower"] < 0.8 < ci["upper"] <= 1.0

    bci = bootstrap_mean_ci([0.2, 0.4, 0.6, 0.8, 1.0], n_bootstrap=200, seed=42)
    assert bci is not None
    assert bci["lower"] <= 0.6 <= bci["upper"]
