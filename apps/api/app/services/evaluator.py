"""Core evaluation runner connecting datasets, adapters, metrics, bias checks, insights, and passports."""
from __future__ import annotations

import hashlib
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy.orm import Session

# Ensure monorepo `packages/` modules are importable cleanly.
ROOT_DIR = Path(__file__).resolve().parents[4]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from packages.metrics.registry import compute_metrics_for_task  # noqa: E402
from importlib import import_module  # noqa: E402

_eval_passport = import_module("packages.evaluation-core.passport")
_eval_stats = import_module("packages.evaluation-core.stats")
_bench_bias = import_module("packages.benchmark-engine.bias")

build_reproducibility_passport = _eval_passport.build_reproducibility_passport
wilson_confidence_interval = _eval_stats.wilson_confidence_interval
detect_benchmark_biases = _bench_bias.detect_benchmark_biases

from ..config import get_settings  # noqa: E402
from ..models import Benchmark, EvaluationRun  # noqa: E402
from .insights import generate_grounded_insights  # noqa: E402
from .router import route_execution_strategy  # noqa: E402


def _deterministic_demo_prediction(
    model_repo_id: str,
    prompt: str,
    expected: str,
    seed: int,
) -> str:
    """Produce a deterministic, reproducible smoke-test prediction for simulated_demo mode.

    Different model IDs deterministically exhibit different synthetic hit rates strictly
    so the comparison studio and report generator can be exercised end-to-end without a GPU.
    """
    model_digest = int(hashlib.sha256(f"{model_repo_id}:{seed}".encode()).hexdigest()[:8], 16)
    base_hit_rate = 0.45 + (model_digest % 45) / 100.0  # deterministic in [0.45, 0.89]
    item_digest = int(hashlib.sha256(f"{model_repo_id}:{prompt}:{seed}".encode()).hexdigest()[:8], 16)
    roll = (item_digest % 1000) / 1000.0
    if roll <= base_hit_rate:
        return expected
    tokens = expected.split()
    if len(tokens) > 2:
        return " ".join(tokens[:-1]) + " approximate"
    if expected.isdigit():
        return str(int(expected) + ((item_digest % 3) + 1))
    return f"uncertain {expected[:2]}"


def _call_hf_inference(model_repo_id: str, prompt: str, max_tokens: int, temperature: float) -> str:
    settings = get_settings()
    url = f"https://api-inference.huggingface.co/models/{model_repo_id}"
    headers = {"Authorization": f"Bearer {settings.hf_token}"}
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": max_tokens,
            "temperature": max(0.01, temperature) if temperature > 0 else 0.01,
            "do_sample": temperature > 0,
            "return_full_text": False,
        },
    }
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    if isinstance(data, list) and data and isinstance(data[0], dict):
        return str(data[0].get("generated_text") or "").strip()
    if isinstance(data, dict) and "generated_text" in data:
        return str(data["generated_text"]).strip()
    return str(data).strip()


def execute_evaluation(
    db: Session,
    *,
    benchmark: Benchmark,
    model_repo_id: str,
    model_revision: str = "main",
    experiment_name: str = "",
    sample_limit: int = 12,
    random_seed: int = 42,
    temperature: float = 0.0,
    max_tokens: int = 64,
    requested_mode: str = "auto",
    selected_metrics: list[str] | None = None,
) -> EvaluationRun:
    """Execute a benchmark run, compute real metrics, detect biases, persist results & passport."""
    route = route_execution_strategy(requested_mode, model_repo_id)
    mode = route["mode"]
    result_tier = route["result_tier"]

    all_samples = list(benchmark.samples)
    rng = random.Random(random_seed)
    if sample_limit < len(all_samples):
        chosen_samples = rng.sample(all_samples, sample_limit)
    else:
        chosen_samples = all_samples

    exp_name = experiment_name.strip() or f"{model_repo_id.split('/')[-1]} on {benchmark.slug}"
    logs: list[str] = [
        f"[{datetime.now(timezone.utc).isoformat()}] Starting evaluation: {exp_name}",
        f"Router selected execution_mode={mode} ({route['reason']})",
        f"Loaded {len(chosen_samples)} sample(s) from {benchmark.slug} v{benchmark.version} (seed={random_seed})",
    ]

    run = EvaluationRun(
        experiment_name=exp_name,
        model_repo_id=model_repo_id,
        model_revision=model_revision,
        benchmark_id=benchmark.id,
        benchmark_slug=benchmark.slug,
        benchmark_version=benchmark.version,
        task=benchmark.category,
        execution_mode=mode,
        result_tier=result_tier,
        status="running",
        sample_count=len(chosen_samples),
        random_seed=random_seed,
        config_json={
            "temperature": temperature,
            "max_tokens": max_tokens,
            "sample_limit": sample_limit,
            "requested_mode": requested_mode,
            "selected_metrics": selected_metrics or benchmark.default_metrics,
        },
        logs_json=logs,
    )
    db.add(run)
    db.flush()

    predictions: list[str] = []
    references: list[str] = []
    latencies_ms: list[float] = []
    sample_outputs: list[dict[str, Any]] = []
    samples_payload: list[dict[str, Any]] = []
    code_pass_flags: list[bool] = []

    t_start = time.perf_counter()
    try:
        for idx, sample in enumerate(chosen_samples):
            item_t0 = time.perf_counter()
            if mode == "hf_inference":
                pred = _call_hf_inference(model_repo_id, sample.prompt, max_tokens, temperature)
            else:
                pred = _deterministic_demo_prediction(model_repo_id, sample.prompt, sample.expected_output, random_seed)
            item_ms = (time.perf_counter() - item_t0) * 1000.0
            if mode == "simulated_demo":
                # Keep latency strictly honest as tiny local execution time.
                item_ms = round(max(0.05, item_ms), 3)

            predictions.append(pred)
            references.append(sample.expected_output)
            latencies_ms.append(item_ms)
            is_match = pred.strip().lower() == sample.expected_output.strip().lower()
            if benchmark.category == "coding":
                code_pass_flags.append(is_match)

            samples_payload.append({
                "id": sample.external_id,
                "prompt": sample.prompt,
                "expected_output": sample.expected_output,
                "category": sample.category,
                "language": sample.language,
            })
            sample_outputs.append({
                "index": idx + 1,
                "sample_id": sample.external_id,
                "prompt": sample.prompt,
                "expected": sample.expected_output,
                "prediction": pred,
                "exact_match": is_match,
                "latency_ms": round(item_ms, 3),
            })

        total_duration = max(0.0005, time.perf_counter() - t_start)

        metric_objs = compute_metrics_for_task(
            task=benchmark.category,
            predictions=predictions,
            references=references,
            selected_metrics=selected_metrics or benchmark.default_metrics,
            latencies_ms=latencies_ms,
            total_duration_s=total_duration,
            code_pass_flags=code_pass_flags if benchmark.category == "coding" else None,
        )
        metrics_dict = {k: v.to_dict() for k, v in metric_objs.items()}

        primary_key = (
            "pass_at_1" if "pass_at_1" in metrics_dict
            else "accuracy" if "accuracy" in metrics_dict
            else "exact_match" if "exact_match" in metrics_dict
            else "f1" if "f1" in metrics_dict
            else next(iter(metrics_dict.keys()), "accuracy")
        )
        primary_score = float(metrics_dict[primary_key]["value"]) if primary_key in metrics_dict else None

        ci = None
        if primary_key in ("accuracy", "exact_match", "pass_at_1") and primary_score is not None:
            successes = int(round(primary_score * len(chosen_samples)))
            ci = wilson_confidence_interval(successes, len(chosen_samples))

        bias_report = detect_benchmark_biases(
            samples_payload,
            task=benchmark.category,
            selected_metrics=list(metrics_dict.keys()),
        )

        insights = generate_grounded_insights(
            model_repo_id=model_repo_id,
            benchmark_name=benchmark.name,
            task=benchmark.category,
            execution_mode=mode,
            sample_count=len(chosen_samples),
            metrics=metrics_dict,
            bias_report=bias_report,
            confidence_interval=ci,
        )

        limitations = [
            "OpenBench mini benchmark sample — not a full official benchmark score.",
            "SHA-256 passport verifies metadata integrity only; it does not attest third-party compute.",
        ]
        if mode == "simulated_demo":
            limitations.insert(0, "SIMULATED DEMO RUN: deterministic smoke-test predictions, NOT real LLM inference.")

        passport = build_reproducibility_passport(
            evaluation_id=run.id,
            model_repo=model_repo_id,
            model_revision=model_revision,
            dataset_repo=benchmark.slug,
            dataset_revision=benchmark.version,
            benchmark_version=benchmark.version,
            execution_mode=mode,
            generation_params={
                "temperature": temperature,
                "max_tokens": max_tokens,
                "sample_limit": len(chosen_samples),
            },
            random_seed=random_seed,
            metrics={k: v["value"] for k, v in metrics_dict.items()},
            sample_count=len(chosen_samples),
            execution_status="completed",
            limitations=limitations,
            config_payload=run.config_json,
            samples_payload=samples_payload,
        )

        logs.append(f"Computed metrics: {', '.join(f'{k}={v['value']}' for k, v in metrics_dict.items())}")
        logs.append(f"Generated Reproducibility Passport sha256={passport['passport_sha256'][:16]}...")
        logs.append(f"[{datetime.now(timezone.utc).isoformat()}] Evaluation completed in {total_duration:.4f}s")

        run.status = "completed"
        run.metrics_json = metrics_dict
        run.primary_score = primary_score
        run.primary_metric_name = primary_key
        run.confidence_interval_json = ci
        run.bias_report_json = bias_report
        run.insights_json = insights
        run.sample_outputs_json = sample_outputs
        run.passport_json = passport
        run.logs_json = logs
        run.duration_seconds = round(total_duration, 4)
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)
        return run

    except Exception as exc:
        logs.append(f"ERROR: {type(exc).__name__}: {exc}")
        run.status = "failed"
        run.error_message = f"{type(exc).__name__}: {exc}"
        run.logs_json = logs
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)
        return run
