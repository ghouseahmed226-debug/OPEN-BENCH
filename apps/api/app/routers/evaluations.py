"""Evaluation execution, experiment history, reproducibility passport verification, and report export."""
from __future__ import annotations

import sys
from importlib import import_module
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parents[4]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

_eval_passport = import_module("packages.evaluation-core.passport")
verify_passport = _eval_passport.verify_passport

from ..database import get_db  # noqa: E402
from ..models import AuditLog, Benchmark, EvaluationRun  # noqa: E402
from ..schemas import EvaluationCreateRequest, EvaluationResponse  # noqa: E402
from ..services.evaluator import execute_evaluation  # noqa: E402
from ..services.reports import render_csv_report, render_json_report, render_markdown_report  # noqa: E402

router = APIRouter(prefix="/api/v1/evaluations", tags=["Evaluations"])


@router.get("", response_model=list[EvaluationResponse])
def list_evaluations(
    model_repo_id: str | None = Query(default=None),
    benchmark_slug: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[EvaluationRun]:
    q = db.query(EvaluationRun)
    if model_repo_id:
        q = q.filter(EvaluationRun.model_repo_id == model_repo_id)
    if benchmark_slug:
        q = q.filter(EvaluationRun.benchmark_slug == benchmark_slug)
    return q.order_by(EvaluationRun.created_at.desc()).limit(limit).all()


@router.post("", response_model=EvaluationResponse, status_code=status.HTTP_201_CREATED)
def run_evaluation(payload: EvaluationCreateRequest, db: Session = Depends(get_db)) -> EvaluationRun:
    bench = db.query(Benchmark).filter(Benchmark.slug == payload.benchmark_slug).first()
    if not bench:
        raise HTTPException(status_code=404, detail=f"Benchmark '{payload.benchmark_slug}' not found.")

    run = execute_evaluation(
        db,
        benchmark=bench,
        model_repo_id=payload.model_repo_id,
        model_revision=payload.model_revision,
        experiment_name=payload.experiment_name,
        sample_limit=payload.sample_limit,
        random_seed=payload.random_seed,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
        requested_mode=payload.execution_mode,
        selected_metrics=payload.selected_metrics,
    )
    db.add(AuditLog(
        action="evaluation.run",
        actor="user",
        target_type="evaluation",
        target_id=run.id,
        details_json={"model": run.model_repo_id, "benchmark": run.benchmark_slug, "mode": run.execution_mode},
    ))
    db.commit()
    return run


@router.get("/{eval_id}", response_model=EvaluationResponse)
def get_evaluation(eval_id: str, db: Session = Depends(get_db)) -> EvaluationRun:
    run = db.query(EvaluationRun).filter(EvaluationRun.id == eval_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found.")
    return run


@router.get("/{eval_id}/passport")
def get_evaluation_passport(eval_id: str, db: Session = Depends(get_db)) -> dict:
    run = db.query(EvaluationRun).filter(EvaluationRun.id == eval_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found.")
    return {
        "evaluation_id": run.id,
        "passport": run.passport_json,
        "verification": verify_passport(run.passport_json or {}),
    }


@router.get("/{eval_id}/citation")
def get_evaluation_citation(eval_id: str, db: Session = Depends(get_db)) -> dict:
    run = db.query(EvaluationRun).filter(EvaluationRun.id == eval_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found.")
    year = run.created_at.year if run.created_at else 2026
    short_id = run.id[:8]
    mode_note = (
        " [SIMULATED DEMO — NOT REAL MODEL INFERENCE]"
        if run.execution_mode == "simulated_demo"
        else ""
    )
    passport_sha = (run.passport_json or {}).get("passport_sha256", "unavailable")[:16]
    bibtex = (
        f"@misc{{openbench_{short_id},\n"
        f"  title={{OpenBench AI Evaluation: {run.model_repo_id} on {run.benchmark_slug}{mode_note}}},\n"
        f"  author={{OpenBench AI}},\n"
        f"  year={{{year}}},\n"
        f"  note={{eval_id={run.id}, mode={run.execution_mode}, seed={run.random_seed}, "
        f"samples={run.sample_count}, {run.primary_metric_name}={run.primary_score}, passport_sha256={passport_sha}...}}\n"
        f"}}"
    )
    plain = (
        f"OpenBench AI ({year}). Evaluation of {run.model_repo_id} on {run.benchmark_slug} "
        f"v{run.benchmark_version} ({run.primary_metric_name}={run.primary_score}, N={run.sample_count}, "
        f"seed={run.random_seed}, mode={run.execution_mode}{mode_note}). ID: {run.id}."
    )
    return {
        "evaluation_id": run.id,
        "execution_mode": run.execution_mode,
        "bibtex": bibtex,
        "plain_text": plain,
    }


@router.get("/{eval_id}/report")
def export_evaluation_report(
    eval_id: str,
    format: str = Query(default="markdown", pattern=r"^(markdown|json|csv)$"),
    db: Session = Depends(get_db),
):
    run = db.query(EvaluationRun).filter(EvaluationRun.id == eval_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found.")
    if format == "json":
        return render_json_report(run)
    if format == "csv":
        return Response(
            content=render_csv_report(run),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="openbench-{run.id[:8]}.csv"'},
        )
    return Response(
        content=render_markdown_report(run),
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="openbench-{run.id[:8]}.md"'},
    )
