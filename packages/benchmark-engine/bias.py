"""Automated evaluation quality and bias warning detector.

Important: These heuristics surface potential quality issues and risks.
They do NOT prove the absence of bias, contamination, or data leakage.
"""
from __future__ import annotations

from collections import Counter
from typing import Any


def detect_benchmark_biases(
    samples: list[dict[str, Any]],
    *,
    task: str = "general_reasoning",
    selected_metrics: list[str] | None = None,
    reference_train_prompts: list[str] | None = None,
) -> dict[str, Any]:
    """Inspect benchmark samples and configuration for common quality & bias flags."""
    findings: list[dict[str, Any]] = []
    n = len(samples)

    if n == 0:
        findings.append({
            "code": "EMPTY_DATASET",
            "severity": "critical",
            "title": "Empty benchmark dataset",
            "explanation": "No samples were provided for evaluation.",
            "recommendation": "Provide at least 20-50 representative samples before drawing conclusions.",
        })
        return {
            "sample_count": 0,
            "findings": findings,
            "disclaimer": "Automated checks flag potential risks only and cannot prove absence of bias or leakage.",
        }

    # 1. Small sample size
    if n < 30:
        findings.append({
            "code": "SMALL_SAMPLE_SIZE",
            "severity": "high" if n < 10 else "medium",
            "title": "Small sample size",
            "explanation": f"Only {n} samples are present. With small N, a single sample flips accuracy by {100.0 / n:.1f}%.",
            "recommendation": "Treat scores as preliminary smoke tests. Expand to >=100 samples for comparative claims.",
        })

    # 2. Missing labels
    missing = sum(
        1 for s in samples
        if not str(s.get("expected_output") or s.get("answer") or s.get("label") or "").strip()
    )
    if missing > 0:
        findings.append({
            "code": "MISSING_LABELS",
            "severity": "high",
            "title": "Missing reference labels",
            "explanation": f"{missing} of {n} samples are missing an expected answer/label.",
            "recommendation": "Fill missing labels or exclude unlabeled items before computing reference-based metrics.",
        })

    # 3. Duplicate samples
    prompts = [" ".join(str(s.get("prompt") or s.get("question") or "").lower().split()) for s in samples]
    dup_count = sum(v - 1 for v in Counter(prompts).values() if v > 1)
    if dup_count > 0:
        findings.append({
            "code": "DUPLICATE_SAMPLES",
            "severity": "medium",
            "title": "Duplicate prompts detected",
            "explanation": f"Found {dup_count} duplicate prompt(s), which can artificially weight repeated items.",
            "recommendation": "Deduplicate samples and verify unique sample IDs.",
        })

    # 4. Class / label imbalance (when repeated categorical labels exist)
    labels = [str(s.get("expected_output") or s.get("answer") or s.get("label") or "").strip().lower() for s in samples]
    non_empty_labels = [lbl for lbl in labels if lbl]
    if non_empty_labels:
        counts = Counter(non_empty_labels)
        most_common_lbl, most_common_cnt = counts.most_common(1)[0]
        if len(counts) > 1 and most_common_cnt / len(non_empty_labels) >= 0.7 and len(non_empty_labels) >= 5:
            findings.append({
                "code": "CLASS_IMBALANCE",
                "severity": "medium",
                "title": "Label / answer imbalance",
                "explanation": f"Label '{most_common_lbl}' accounts for {100.0 * most_common_cnt / len(non_empty_labels):.1f}% of items.",
                "recommendation": "Stratify the dataset or report balanced/macro metrics alongside accuracy.",
            })

    # 5. Language representation gap
    langs = [str(s.get("language") or "en").lower() for s in samples]
    lang_counts = Counter(langs)
    if len(lang_counts) == 1 and "en" in lang_counts:
        findings.append({
            "code": "LANGUAGE_GAP",
            "severity": "info",
            "title": "Single-language coverage (English only)",
            "explanation": "All samples are tagged English (or untagged, defaulting to English).",
            "recommendation": "Do not generalize results to multilingual performance without non-English subsets.",
        })

    # 6. Potential train-test overlap / leakage heuristic
    if reference_train_prompts:
        train_set = {" ".join(p.lower().split()) for p in reference_train_prompts}
        overlap = sum(1 for p in prompts if p in train_set)
        if overlap > 0:
            findings.append({
                "code": "POTENTIAL_LEAKAGE",
                "severity": "critical",
                "title": "Potential train-test prompt overlap",
                "explanation": f"{overlap} evaluation prompt(s) exactly match reference training prompts.",
                "recommendation": "Audit dataset provenance and remove contaminated items.",
            })
    else:
        findings.append({
            "code": "CONTAMINATION_UNVERIFIED",
            "severity": "info",
            "title": "Pretraining contamination unverified",
            "explanation": "No external training corpus was supplied for overlap scanning.",
            "recommendation": "Prefer newly authored or held-out evaluation splits for high-stakes claims.",
        })

    # 7. Metric selection suitability warning
    if selected_metrics:
        if task == "summarization" and "exact_match" in selected_metrics:
            findings.append({
                "code": "MISLEADING_METRIC",
                "severity": "medium",
                "title": "Exact Match on open-ended task",
                "explanation": "Exact Match penalizes valid paraphrases in summarization.",
                "recommendation": "Use ROUGE-L, F1, BLEU, or human evaluation for summarization.",
            })

    severity_rank = {"critical": 4, "high": 3, "medium": 2, "info": 1}
    findings.sort(key=lambda item: severity_rank.get(item["severity"], 0), reverse=True)

    return {
        "sample_count": n,
        "language_distribution": dict(lang_counts),
        "finding_count": len(findings),
        "highest_severity": findings[0]["severity"] if findings else "none",
        "findings": findings,
        "disclaimer": "Automated checks flag potential risks only and cannot prove absence of bias or leakage.",
    }
