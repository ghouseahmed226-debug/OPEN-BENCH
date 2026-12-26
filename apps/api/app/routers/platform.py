"""Comparisons, Leaderboards, Insights, Experiments, Reports, and Community endpoints."""
from __future__ import annotations

from collections import defaultdict
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import CommunitySubmission, EvaluationRun
from ..schemas import CommunitySubmissionRequest, CommunitySubmissionResponse

compare_router = APIRouter(prefix="/api/v1/comparisons", tags=["Comparisons"])
leaderboard_router = APIRouter(prefix="/api/v1/leaderboards", tags=["Leaderboards"])
insights_router = APIRouter(prefix="/api/v1/insights", tags=["Insights"])
community_router = APIRouter(prefix="/api/v1/community", tags=["Community"])


@compare_router.get("")
def compare_models(
    models: str = Query(..., description="Comma-separated model repo IDs"),
    benchmark_slug: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    model_list = [m.strip() for m in models.split(",") if m.strip()]
    if len(model_list) < 2:
        raise HTTPException(status_code=400, detail="Provide at least two comma-separated model repo IDs.")

    q = db.query(EvaluationRun).filter(EvaluationRun.model_repo_id.in_(model_list), EvaluationRun.status == "completed")
    if benchmark_slug:
        q = q.filter(EvaluationRun.benchmark_slug == benchmark_slug)
    runs = q.order_by(EvaluationRun.created_at.desc()).all()

    by_benchmark: dict[str, dict[str, EvaluationRun]] = defaultdict(dict)
    for r in runs:
        if r.model_repo_id not in by_benchmark[r.benchmark_slug]:
            by_benchmark[r.benchmark_slug][r.model_repo_id] = r

    matrix = []
    config_warnings = []
    for slug, model_runs in by_benchmark.items():
        seeds = {r.random_seed for r in model_runs.values()}
        modes = {r.execution_mode for r in model_runs.values()}
        sample_counts = {r.sample_count for r in model_runs.values()}
        if len(seeds) > 1 or len(modes) > 1 or len(sample_counts) > 1:
            config_warnings.append(
                f"Benchmark '{slug}' has mismatched configs across models (seeds={sorted(seeds)}, modes={sorted(modes)}, sample_counts={sorted(sample_counts)})."
            )
        row: dict = {"benchmark_slug": slug, "task": next(iter(model_runs.values())).task, "models": {}}
        for mid in model_list:
            run = model_runs.get(mid)
            row["models"][mid] = (
                {
                    "evaluation_id": run.id,
                    "primary_metric": run.primary_metric_name,
                    "primary_score": run.primary_score,
                    "execution_mode": run.execution_mode,
                    "sample_count": run.sample_count,
                    "latency_ms": (run.metrics_json.get("latency_ms") or {}).get("value"),
                    "f1": (run.metrics_json.get("f1") or {}).get("value"),
                    "exact_match": (run.metrics_json.get("exact_match") or {}).get("value"),
                }
                if run else None
            )
        matrix.append(row)

    return {
        "models": model_list,
        "benchmark_count": len(matrix),
        "matrix": matrix,
        "configuration_warnings": config_warnings,
    }


@leaderboard_router.get("")
def get_leaderboard(
    benchmark_slug: str | None = Query(default=None),
    tier: str | None = Query(default=None, description="official | openbench_community | sample_demo"),
    db: Session = Depends(get_db),
) -> dict:
    q = db.query(EvaluationRun).filter(EvaluationRun.status == "completed")
    if benchmark_slug:
        q = q.filter(EvaluationRun.benchmark_slug == benchmark_slug)
    if tier:
        q = q.filter(EvaluationRun.result_tier == tier)
    runs = q.order_by(EvaluationRun.primary_score.desc().nullslast(), EvaluationRun.created_at.desc()).limit(100).all()

    entries = []
    for rank, r in enumerate(runs, start=1):
        entries.append({
            "rank": rank,
            "evaluation_id": r.id,
            "model_repo_id": r.model_repo_id,
            "benchmark_slug": r.benchmark_slug,
            "benchmark_version": r.benchmark_version,
            "task": r.task,
            "primary_metric": r.primary_metric_name,
            "score": r.primary_score,
            "sample_count": r.sample_count,
            "execution_mode": r.execution_mode,
            "result_tier": r.result_tier,
            "random_seed": r.random_seed,
            "passport_sha256": (r.passport_json or {}).get("passport_sha256"),
            "created_at": r.created_at.isoformat(),
        })
    return {
        "benchmark_slug": benchmark_slug,
        "tier_filter": tier,
        "ranking_rules": "Sorted by primary_score descending. sample_demo runs are strictly separated from official/community tiers.",
        "entries": entries,
    }


@insights_router.get("")
def list_recent_insights(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)) -> dict:
    runs = (
        db.query(EvaluationRun)
        .filter(EvaluationRun.status == "completed")
        .order_by(EvaluationRun.created_at.desc())
        .limit(limit)
        .all()
    )
    return {
        "count": len(runs),
        "items": [
            {
                "evaluation_id": r.id,
                "experiment_name": r.experiment_name,
                "model_repo_id": r.model_repo_id,
                "benchmark_slug": r.benchmark_slug,
                "execution_mode": r.execution_mode,
                "primary_metric": r.primary_metric_name,
                "primary_score": r.primary_score,
                "insights": r.insights_json,
                "bias_report": r.bias_report_json,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ],
    }


@community_router.get("/submissions", response_model=list[CommunitySubmissionResponse])
def list_submissions(db: Session = Depends(get_db)) -> list[CommunitySubmission]:
    return db.query(CommunitySubmission).order_by(CommunitySubmission.created_at.desc()).limit(100).all()


@community_router.post("/submissions", response_model=CommunitySubmissionResponse, status_code=status.HTTP_201_CREATED)
def create_submission(payload: CommunitySubmissionRequest, db: Session = Depends(get_db)) -> CommunitySubmission:
    sub = CommunitySubmission(
        title=payload.title,
        submission_type=payload.submission_type,
        author=payload.author,
        description=payload.description,
        payload_url=payload.payload_url,
        status="pending_review",
        notes="Community submissions never automatically overwrite trusted benchmark results.",
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub
