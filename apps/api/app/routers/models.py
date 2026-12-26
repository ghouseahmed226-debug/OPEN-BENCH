"""Model discovery (Hugging Face Hub API) and local model registry endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AuditLog, EvaluationRun, ModelRecord
from ..schemas import CustomModelRequest, ModelImportRequest, ModelResponse
from ..services.hf_client import fetch_hf_model_metadata, search_hf_models

router = APIRouter(prefix="/api/v1/models", tags=["Models"])


@router.get("", response_model=list[ModelResponse])
def list_registered_models(
    q: str = Query(default=""),
    task: str | None = Query(default=None),
    favorites_only: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> list[ModelRecord]:
    query = db.query(ModelRecord)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter((ModelRecord.repo_id.ilike(like)) | (ModelRecord.name.ilike(like)) | (ModelRecord.provider.ilike(like)))
    if task:
        query = query.filter(ModelRecord.task == task)
    if favorites_only:
        query = query.filter(ModelRecord.is_favorite.is_(True))
    return query.order_by(ModelRecord.is_favorite.desc(), ModelRecord.created_at.desc()).all()


@router.get("/discover")
def discover_hf_models(
    q: str = Query(default="instruct"),
    task: str | None = Query(default=None),
    limit: int = Query(default=12, ge=1, le=50),
    sort: str = Query(default="downloads"),
) -> dict:
    return search_hf_models(query=q, task=task, limit=limit, sort=sort)


@router.post("/import", response_model=ModelResponse)
def import_model_from_hf(payload: ModelImportRequest, db: Session = Depends(get_db)) -> ModelRecord:
    existing = db.query(ModelRecord).filter(ModelRecord.repo_id == payload.repo_id).first()
    meta = fetch_hf_model_metadata(payload.repo_id, payload.revision)
    if existing:
        existing.architecture = meta.get("architecture", existing.architecture)
        existing.task = meta.get("task", existing.task)
        existing.license = meta.get("license", existing.license)
        existing.revision = meta.get("revision", existing.revision)
        existing.parameter_count = meta.get("parameter_count") or existing.parameter_count
        existing.context_window = meta.get("context_window") or existing.context_window
        existing.languages = meta.get("languages", existing.languages)
        existing.tags = meta.get("tags", existing.tags)
        existing.downloads = meta.get("downloads") if meta.get("downloads") is not None else existing.downloads
        existing.likes = meta.get("likes") if meta.get("likes") is not None else existing.likes
        existing.metadata_json = meta
        db.commit()
        db.refresh(existing)
        return existing

    record = ModelRecord(
        repo_id=meta["repo_id"],
        name=meta["name"],
        provider=meta["provider"],
        architecture=meta["architecture"],
        task=meta["task"],
        license=meta["license"],
        revision=meta["revision"],
        parameter_count=meta.get("parameter_count"),
        context_window=meta.get("context_window"),
        languages=meta.get("languages", []),
        tags=meta.get("tags", []),
        model_card_summary=meta.get("model_card_summary", ""),
        source_url=meta.get("source_url", f"https://huggingface.co/{payload.repo_id}"),
        downloads=meta.get("downloads"),
        likes=meta.get("likes"),
        metadata_json=meta,
    )
    db.add(record)
    db.add(AuditLog(action="model.import", actor="user", target_type="model", target_id=record.repo_id))
    db.commit()
    db.refresh(record)
    return record


@router.post("/custom", response_model=ModelResponse)
def register_custom_endpoint(payload: CustomModelRequest, db: Session = Depends(get_db)) -> ModelRecord:
    if db.query(ModelRecord).filter(ModelRecord.repo_id == payload.repo_id).first():
        raise HTTPException(status_code=409, detail="Model repo_id already exists.")
    record = ModelRecord(
        repo_id=payload.repo_id,
        name=payload.name,
        provider="custom",
        architecture="external-endpoint",
        task=payload.task,
        license=payload.license,
        revision="custom",
        model_card_summary=payload.description or "Custom user-registered inference endpoint.",
        source_url=payload.endpoint_url,
        is_custom_endpoint=True,
        endpoint_url=payload.endpoint_url,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.post("/{repo_id:path}/favorite")
def toggle_favorite(repo_id: str, db: Session = Depends(get_db)) -> dict:
    model = db.query(ModelRecord).filter(ModelRecord.repo_id == repo_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found in registry.")
    model.is_favorite = not model.is_favorite
    db.commit()
    return {"repo_id": model.repo_id, "is_favorite": model.is_favorite}


@router.get("/{repo_id:path}")
def get_model_detail(repo_id: str, db: Session = Depends(get_db)) -> dict:
    model = db.query(ModelRecord).filter(ModelRecord.repo_id == repo_id).first()
    if not model:
        meta = fetch_hf_model_metadata(repo_id)
        return {"model": meta, "in_registry": False, "evaluations": []}
    runs = (
        db.query(EvaluationRun)
        .filter(EvaluationRun.model_repo_id == repo_id)
        .order_by(EvaluationRun.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "model": ModelResponse.model_validate(model).model_dump(),
        "in_registry": True,
        "evaluations": [
            {
                "id": r.id,
                "benchmark_slug": r.benchmark_slug,
                "primary_metric_name": r.primary_metric_name,
                "primary_score": r.primary_score,
                "execution_mode": r.execution_mode,
                "sample_count": r.sample_count,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ],
    }
