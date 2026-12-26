"""Pydantic v2 request and response schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str


class ModelImportRequest(BaseModel):
    repo_id: str = Field(min_length=2, max_length=255)
    revision: str = "main"


class CustomModelRequest(BaseModel):
    repo_id: str = Field(min_length=2, max_length=255)
    name: str = Field(min_length=2, max_length=255)
    endpoint_url: str = Field(min_length=8, max_length=512)
    task: str = "text-generation"
    license: str = "custom"
    description: str = ""


class ModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    repo_id: str
    name: str
    provider: str
    architecture: str
    task: str
    license: str
    revision: str
    parameter_count: str | None = None
    context_window: int | None = None
    languages: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    model_card_summary: str = ""
    source_url: str = ""
    is_favorite: bool = False
    is_custom_endpoint: bool = False
    endpoint_url: str | None = None
    downloads: int | None = None
    likes: int | None = None
    created_at: datetime


class BenchmarkSampleInput(BaseModel):
    external_id: str | None = None
    prompt: str = Field(min_length=1)
    expected_output: str = Field(min_length=1)
    category: str = "general"
    language: str = "en"


class BenchmarkCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=255)
    slug: str = Field(min_length=3, max_length=128, pattern=r"^[a-z0-9][a-z0-9\-_]*$")
    category: str = "general_reasoning"
    version: str = "1.0.0"
    description: str = ""
    license: str = "apache-2.0"
    default_metrics: list[str] = Field(default_factory=lambda: ["accuracy", "exact_match", "f1", "latency_ms"])
    samples: list[BenchmarkSampleInput] = Field(min_length=1)


class BenchmarkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    category: str
    version: str
    description: str
    license: str
    source_type: str
    source_reference: str
    default_metrics: list[str]
    sample_count: int
    is_official: bool
    created_by: str | None = None
    created_at: datetime


class EvaluationCreateRequest(BaseModel):
    experiment_name: str = Field(default="", max_length=255)
    model_repo_id: str = Field(min_length=2, max_length=255)
    model_revision: str = "main"
    benchmark_slug: str = Field(min_length=2, max_length=128)
    sample_limit: int = Field(default=12, ge=1, le=200)
    random_seed: int = Field(default=42, ge=0, le=2_147_483_647)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_tokens: int = Field(default=64, ge=1, le=1024)
    execution_mode: str = Field(
        default="auto",
        description="auto | hf_inference | simulated_demo",
    )
    selected_metrics: list[str] | None = None


class EvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    experiment_name: str
    model_repo_id: str
    model_revision: str
    benchmark_id: str
    benchmark_slug: str
    benchmark_version: str
    task: str
    execution_mode: str
    result_tier: str
    status: str
    sample_count: int
    random_seed: int
    config_json: dict[str, Any]
    metrics_json: dict[str, Any]
    primary_score: float | None = None
    primary_metric_name: str
    confidence_interval_json: dict[str, Any] | None = None
    bias_report_json: dict[str, Any]
    insights_json: dict[str, Any]
    sample_outputs_json: list[dict[str, Any]]
    passport_json: dict[str, Any]
    logs_json: list[str]
    error_message: str | None = None
    duration_seconds: float | None = None
    created_at: datetime
    completed_at: datetime | None = None


class CommunitySubmissionRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    submission_type: str = Field(default="benchmark", pattern=r"^(benchmark|dataset|evaluation)$")
    author: str = Field(default="community-contributor", min_length=2, max_length=128)
    description: str = Field(min_length=10, max_length=4000)
    payload_url: str | None = None


class CommunitySubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    submission_type: str
    author: str
    description: str
    payload_url: str | None = None
    status: str
    notes: str
    created_at: datetime
