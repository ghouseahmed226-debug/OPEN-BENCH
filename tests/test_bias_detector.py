"""Unit tests for dataset schema validation and bias/quality detection."""
from importlib import import_module

_validator = import_module("packages.benchmark-engine.validator")
_bias = import_module("packages.benchmark-engine.bias")

validate_dataset_samples = _validator.validate_dataset_samples
detect_benchmark_biases = _bias.detect_benchmark_biases


def test_validate_catches_duplicates_and_missing():
    samples = [
        {"prompt": "What is 1+1?", "expected_output": "2"},
        {"prompt": "what is 1+1?", "expected_output": "2"},
        {"prompt": "Missing answer?", "expected_output": ""},
    ]
    res = validate_dataset_samples(samples)
    assert res["valid"] is False
    assert 1 in res["duplicate_indices"]
    assert 2 in res["missing_expected_indices"]


def test_bias_detector_flags_small_sample_imbalance_and_leakage():
    samples = [
        {"prompt": "Q1", "expected_output": "yes"},
        {"prompt": "Q2", "expected_output": "yes"},
        {"prompt": "Q3", "expected_output": "yes"},
        {"prompt": "Q4", "expected_output": "yes"},
        {"prompt": "Q5", "expected_output": "no"},
    ]
    report = detect_benchmark_biases(
        samples,
        task="summarization",
        selected_metrics=["exact_match"],
        reference_train_prompts=["q1"],
    )
    codes = {f["code"] for f in report["findings"]}
    assert "SMALL_SAMPLE_SIZE" in codes
    assert "CLASS_IMBALANCE" in codes
    assert "POTENTIAL_LEAKAGE" in codes
    assert "MISLEADING_METRIC" in codes
