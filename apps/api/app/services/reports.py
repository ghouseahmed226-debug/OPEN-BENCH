"""Publication-ready report exporters (Markdown, JSON, CSV)."""
from __future__ import annotations

import csv
import io
import json
from typing import Any

from ..models import EvaluationRun


def render_markdown_report(run: EvaluationRun) -> str:
    metrics_rows = []
    for key, m in (run.metrics_json or {}).items():
        metrics_rows.append(f"| `{key}` | {m.get('name', key)} | **{m.get('value')}** | {m.get('unit', '')} |")
    metrics_table = "\n".join(metrics_rows) or "| — | No metrics recorded | — | — |"

    ci = run.confidence_interval_json
    ci_line = (
        f"[{ci['lower']:.4f}, {ci['upper']:.4f}] (95% {ci['method']})"
        if ci else "Not computed for this metric/sample size"
    )

    warnings_md = "\n".join(
        f"- **[{f.get('severity', 'info').upper()}] {f.get('title')}**: {f.get('explanation')}"
        for f in (run.bias_report_json or {}).get("findings", [])
    ) or "- None flagged."

    passport = run.passport_json or {}
    passport_sha = passport.get("passport_sha256", "unavailable")

    return f"""# OpenBench AI Evaluation Report

> **Experiment:** {run.experiment_name}  
> **Evaluation ID:** `{run.id}`  
> **Execution Mode:** `{run.execution_mode}` (Tier: `{run.result_tier}`)  
> **Status:** `{run.status}`

## Abstract

This report documents an evaluation of **`{run.model_repo_id}`** (revision `{run.model_revision}`)
on benchmark **`{run.benchmark_slug}`** v`{run.benchmark_version}` (`{run.task}`) over **{run.sample_count}** samples
using random seed `{run.random_seed}`.

## Configuration

```json
{json.dumps(run.config_json, indent=2)}
```

## Results

| Metric Key | Metric Name | Value | Unit |
| :--- | :--- | ---: | :--- |
{metrics_table}

- **Primary Metric (`{run.primary_metric_name}`):** {run.primary_score}
- **Confidence Interval:** {ci_line}
- **Duration:** {run.duration_seconds} s

## Bias & Quality Warnings

{warnings_md}

> {(run.bias_report_json or {}).get("disclaimer", "")}

## Reproducibility Passport

- **Passport SHA-256:** `{passport_sha}`
- **Model Revision:** `{passport.get("model_revision", run.model_revision)}`
- **Dataset Revision:** `{passport.get("dataset_revision", run.benchmark_version)}`
- **Evaluation Date (UTC):** `{passport.get("evaluation_date", "")}`

### Known Limitations

""" + "\n".join(f"- {lim}" for lim in passport.get("known_limitations", [])) + "\n"


def render_csv_report(run: EvaluationRun) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["index", "sample_id", "prompt", "expected", "prediction", "exact_match", "latency_ms"])
    for row in (run.sample_outputs_json or []):
        writer.writerow([
            row.get("index"),
            row.get("sample_id"),
            row.get("prompt"),
            row.get("expected"),
            row.get("prediction"),
            row.get("exact_match"),
            row.get("latency_ms"),
        ])
    return buf.getvalue()


def render_json_report(run: EvaluationRun) -> dict[str, Any]:
    return {
        "evaluation_id": run.id,
        "experiment_name": run.experiment_name,
        "model_repo_id": run.model_repo_id,
        "model_revision": run.model_revision,
        "benchmark_slug": run.benchmark_slug,
        "benchmark_version": run.benchmark_version,
        "task": run.task,
        "execution_mode": run.execution_mode,
        "result_tier": run.result_tier,
        "status": run.status,
        "sample_count": run.sample_count,
        "random_seed": run.random_seed,
        "config": run.config_json,
        "metrics": run.metrics_json,
        "primary_metric_name": run.primary_metric_name,
        "primary_score": run.primary_score,
        "confidence_interval": run.confidence_interval_json,
        "bias_report": run.bias_report_json,
        "insights": run.insights_json,
        "reproducibility_passport": run.passport_json,
        "sample_outputs": run.sample_outputs_json,
        "duration_seconds": run.duration_seconds,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
    }
