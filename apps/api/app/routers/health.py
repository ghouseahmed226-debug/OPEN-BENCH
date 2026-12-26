"""Health, readiness, and platform metadata endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import Benchmark, EvaluationRun, ModelRecord

router = APIRouter(prefix="/api/v1/health", tags=["Health"])


@router.get("")
def health_check(db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "database_connected": db_ok,
        "hf_inference_enabled": bool(settings.hf_inference_enabled and settings.hf_token),
        "counts": {
            "models": db.query(ModelRecord).count(),
            "benchmarks": db.query(Benchmark).count(),
            "evaluations": db.query(EvaluationRun).count(),
        },
    }
