"""Grounded Research Insights generator tied directly to measured evaluation metrics."""
from __future__ import annotations

from typing import Any


def generate_grounded_insights(
    *,
    model_repo_id: str,
    benchmark_name: str,
    task: str,
    execution_mode: str,
    sample_count: int,
    metrics: dict[str, dict[str, Any]],
    bias_report: dict[str, Any],
    confidence_interval: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate structured, non-fabricated insights grounded strictly in recorded run outputs."""
    strengths: list[dict[str, Any]] = []
    weaknesses: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    recommendations: list[str] = []

    if execution_mode == "simulated_demo":
        warnings.append({
            "type": "execution_mode",
            "message": "This run used deterministic simulated_demo execution. Do NOT cite scores as real model performance.",
            "linked_metric": "execution_mode",
        })

    for key in ("accuracy", "exact_match", "f1", "rouge_l", "pass_at_1"):
        m = metrics.get(key)
        if not m:
            continue
        val = float(m.get("value", 0.0))
        pct = f"{val * 100:.1f}%"
        if val >= 0.75:
            strengths.append({
                "title": f"Strong {m.get('name', key)} on {benchmark_name}",
                "detail": f"Recorded {pct} across {sample_count} samples.",
                "linked_metric": key,
                "value": val,
            })
        elif val < 0.5:
            weaknesses.append({
                "title": f"Low {m.get('name', key)} on {benchmark_name}",
                "detail": f"Recorded {pct} across {sample_count} samples, indicating frequent mismatches or formatting errors.",
                "linked_metric": key,
                "value": val,
            })

    lat = metrics.get("latency_ms")
    if lat:
        lat_val = float(lat.get("value", 0.0))
        if lat_val <= 100:
            strengths.append({
                "title": "Low per-sample latency",
                "detail": f"Mean latency was {lat_val:.2f} ms/sample.",
                "linked_metric": "latency_ms",
                "value": lat_val,
            })
        elif lat_val >= 1500:
            weaknesses.append({
                "title": "High per-sample latency",
                "detail": f"Mean latency was {lat_val:.1f} ms/sample.",
                "linked_metric": "latency_ms",
                "value": lat_val,
            })

    if confidence_interval:
        width = confidence_interval["upper"] - confidence_interval["lower"]
        if width > 0.25:
            warnings.append({
                "type": "statistical_precision",
                "message": (
                    f"Wide 95% confidence interval ([{confidence_interval['lower']:.2f}, "
                    f"{confidence_interval['upper']:.2f}]) due to sample size N={sample_count}."
                ),
                "linked_metric": "accuracy",
            })

    for finding in bias_report.get("findings", []):
        if finding.get("severity") in ("critical", "high", "medium"):
            warnings.append({
                "type": finding.get("code", "QUALITY_FLAG"),
                "message": finding.get("explanation", ""),
                "linked_metric": "dataset_quality",
            })

    if sample_count < 30:
        recommendations.append("Evaluate on a larger held-out benchmark (N >= 100) before making leaderboard claims.")
    if task in ("general_reasoning", "math_reasoning"):
        recommendations.append("Pair accuracy/exact_match with manual error inspection on failed samples.")
    if execution_mode == "simulated_demo":
        recommendations.append("Enable HF_INFERENCE_ENABLED=true with a valid HF_TOKEN (or local GPU) for live model inference.")
    recommendations.append(f"Compare {model_repo_id} against a baseline model using the exact same benchmark version and seed.")

    return {
        "model_repo_id": model_repo_id,
        "benchmark_name": benchmark_name,
        "execution_mode": execution_mode,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "warnings": warnings,
        "recommended_next_tests": recommendations,
        "grounding_note": "Every insight references measured fields from this run; no LLM-fabricated metrics are included.",
    }
