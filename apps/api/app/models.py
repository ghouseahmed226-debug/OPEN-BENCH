"""Normalized SQLAlchemy ORM models for OpenBench AI."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="researcher", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ModelRecord(Base):
    __tablename__ = "models"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    repo_id: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str] = mapped_column(String(128), default="huggingface", nullable=False)
    architecture: Mapped[str] = mapped_column(String(128), default="unknown", nullable=False)
    task: Mapped[str] = mapped_column(String(128), default="text-generation", nullable=False)
    license: Mapped[str] = mapped_column(String(128), default="unknown", nullable=False)
    revision: Mapped[str] = mapped_column(String(128), default="main", nullable=False)
    parameter_count: Mapped[str | None] = mapped_column(String(64), nullable=True)
    context_window: Mapped[int | None] = mapped_column(Integer, nullable=True)
    languages: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    model_card_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_url: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_custom_endpoint: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    endpoint_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    downloads: Mapped[int | None] = mapped_column(Integer, nullable=True)
    likes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class Benchmark(Base):
    __tablename__ = "benchmarks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    license: Mapped[str] = mapped_column(String(128), default="apache-2.0", nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), default="openbench_mini", nullable=False)
    source_reference: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    default_metrics: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_official: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    samples: Mapped[list[BenchmarkSample]] = relationship(
        "BenchmarkSample", back_populates="benchmark", cascade="all, delete-orphan"
    )


class BenchmarkSample(Base):
    __tablename__ = "benchmark_samples"
    __table_args__ = (UniqueConstraint("benchmark_id", "external_id", name="uq_bench_sample_ext_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    benchmark_id: Mapped[str] = mapped_column(String(36), ForeignKey("benchmarks.id", ondelete="CASCADE"), index=True)
    external_id: Mapped[str] = mapped_column(String(128), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="general", nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    benchmark: Mapped[Benchmark] = relationship("Benchmark", back_populates="samples")


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    experiment_name: Mapped[str] = mapped_column(String(255), nullable=False)
    model_repo_id: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    model_revision: Mapped[str] = mapped_column(String(128), default="main", nullable=False)
    benchmark_id: Mapped[str] = mapped_column(String(36), ForeignKey("benchmarks.id"), index=True, nullable=False)
    benchmark_slug: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    benchmark_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    task: Mapped[str] = mapped_column(String(64), nullable=False)
    execution_mode: Mapped[str] = mapped_column(String(64), default="simulated_demo", nullable=False)
    result_tier: Mapped[str] = mapped_column(String(64), default="sample_demo", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="queued", index=True, nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    random_seed: Mapped[int] = mapped_column(Integer, default=42, nullable=False)
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    primary_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    primary_metric_name: Mapped[str] = mapped_column(String(64), default="accuracy", nullable=False)
    confidence_interval_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    bias_report_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    insights_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    sample_outputs_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    passport_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    logs_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CommunitySubmission(Base):
    __tablename__ = "community_submissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    submission_type: Mapped[str] = mapped_column(String(64), default="benchmark", nullable=False)
    author: Mapped[str] = mapped_column(String(128), default="anonymous", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    payload_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending_review", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    action: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    actor: Mapped[str] = mapped_column(String(128), default="system", nullable=False)
    target_type: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
