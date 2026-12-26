"""Benchmarks, custom benchmark builder, dataset validation, and metric catalog endpoints."""
from __future__ import annotations

import sys
from importlib import import_module
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parents[4]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from packages.metrics.registry import get_compatible_metrics, list_metrics  # noqa: E402
_bench_validator = import_module("packages.benchmark-engine.validator")
_bench_bias = import_module("packages.benchmark-engine.bias")
validate_dataset_samples = _bench_validator.validate_dataset_samples
detect_benchmark_biases = _bench_bias.detect_benchmark_biases

from ..database import get_db  # noqa: E402
from ..models import AuditLog, Benchmark, BenchmarkSample  # noqa: E402
from ..schemas import BenchmarkCreateRequest, BenchmarkResponse  # noqa: E402

router = APIRouter(prefix="/api/v1/benchmarks", tags=["Benchmarks"])


@router.get("/metrics")
def get_metrics_catalog(task: str | None = Query(default=None)) -> dict:
    items = get_compatible_metrics(task) if task else list_metrics()
    return {"count": len(items), "task": task, "metrics": items}


@router.get("", response_model=list[BenchmarkResponse])
def list_benchmarks(category: str | None = Query(default=None), db: Session = Depends(get_db)) -> list[Benchmark]:
    q = db.query(Benchmark)
    if category:
        q = q.filter(Benchmark.category == category)
    return q.order_by(Benchmark.created_at.asc()).all()


@router.get("/{slug}")
def get_benchmark_detail(slug: str, db: Session = Depends(get_db)) -> dict:
    bench = db.query(Benchmark).filter(Benchmark.slug == slug).first()
    if not bench:
        raise HTTPException(status_code=404, detail="Benchmark not found.")
    samples = [
        {
            "id": s.external_id,
            "prompt": s.prompt,
            "expected_output": s.expected_output,
            "category": s.category,
            "language": s.language,
        }
        for s in bench.samples
    ]
    bias = detect_benchmark_biases(samples, task=bench.category, selected_metrics=bench.default_metrics)
    return {
        "benchmark": BenchmarkResponse.model_validate(bench).model_dump(),
        "samples_preview": samples[:15],
        "bias_analysis": bias,
    }


@router.post("/validate")
def validate_custom_samples(payload: dict) -> dict:
    samples = payload.get("samples") or []
    task = str(payload.get("category") or "general_reasoning")
    validation = validate_dataset_samples(samples)
    bias = detect_benchmark_biases(samples, task=task)
    return {"validation": validation, "bias_analysis": bias}


@router.post("", response_model=BenchmarkResponse, status_code=status.HTTP_201_CREATED)
def create_custom_benchmark(payload: BenchmarkCreateRequest, db: Session = Depends(get_db)) -> Benchmark:
    if db.query(Benchmark).filter(Benchmark.slug == payload.slug).first():
        raise HTTPException(status_code=409, detail=f"Benchmark slug '{payload.slug}' already exists.")

    raw_samples = [s.model_dump() for s in payload.samples]
    validation = validate_dataset_samples(raw_samples)
    if not validation["valid"]:
        raise HTTPException(status_code=422, detail={"message": "Dataset validation failed", "errors": validation["errors"]})

    bench = Benchmark(
        slug=payload.slug,
        name=payload.name,
        category=payload.category,
        version=payload.version,
        description=payload.description,
        license=payload.license,
        source_type="custom_user",
        source_reference="community_builder",
        default_metrics=payload.default_metrics,
        sample_count=len(payload.samples),
        is_official=False,
        created_by="community",
    )
    db.add(bench)
    db.flush()
    for idx, s in enumerate(payload.samples):
        db.add(BenchmarkSample(
            benchmark_id=bench.id,
            external_id=s.external_id or f"{payload.slug}-{idx+1}",
            prompt=s.prompt,
            expected_output=s.expected_output,
            category=s.category or payload.category,
            language=s.language or "en",
        ))
    db.add(AuditLog(action="benchmark.create", actor="community", target_type="benchmark", target_id=bench.slug))
    db.commit()
    db.refresh(bench)
    return bench
