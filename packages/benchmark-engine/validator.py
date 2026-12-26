"""Dataset schema validation and duplicate detection for custom benchmarks."""
from __future__ import annotations

import hashlib
from typing import Any


def validate_dataset_samples(samples: list[dict[str, Any]], require_expected: bool = True) -> dict[str, Any]:
    """Validate a list of benchmark sample dicts and report clear errors/warnings."""
    errors: list[str] = []
    warnings: list[str] = []
    seen_hashes: set[str] = set()
    duplicates: list[int] = []
    missing_expected: list[int] = []
    valid_count = 0

    if not isinstance(samples, list) or len(samples) == 0:
        return {
            "valid": False,
            "total_samples": 0,
            "valid_samples": 0,
            "duplicate_indices": [],
            "missing_expected_indices": [],
            "errors": ["Dataset must contain at least one sample."],
            "warnings": [],
        }

    for idx, sample in enumerate(samples):
        if not isinstance(sample, dict):
            errors.append(f"Row {idx}: sample must be a JSON object.")
            continue
        prompt = sample.get("prompt") or sample.get("question") or sample.get("input")
        expected = sample.get("expected_output") or sample.get("answer") or sample.get("label") or sample.get("reference")

        if not prompt or not str(prompt).strip():
            errors.append(f"Row {idx}: missing required 'prompt' (or 'question'/'input') text.")
            continue

        norm_prompt = " ".join(str(prompt).strip().lower().split())
        digest = hashlib.sha256(norm_prompt.encode("utf-8")).hexdigest()
        if digest in seen_hashes:
            duplicates.append(idx)
        else:
            seen_hashes.add(digest)

        if not expected or not str(expected).strip():
            missing_expected.append(idx)
            if require_expected:
                errors.append(f"Row {idx}: missing required 'expected_output' (or 'answer'/'label').")
                continue

        valid_count += 1

    if duplicates:
        warnings.append(f"Detected {len(duplicates)} duplicate prompt(s) at indices: {duplicates[:10]}.")
    if len(samples) < 10:
        warnings.append(f"Small sample size ({len(samples)}): statistical confidence intervals will be wide.")

    return {
        "valid": len(errors) == 0 and valid_count > 0,
        "total_samples": len(samples),
        "valid_samples": valid_count,
        "duplicate_indices": duplicates,
        "missing_expected_indices": missing_expected,
        "errors": errors[:50],
        "warnings": warnings,
    }
