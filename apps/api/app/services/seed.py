"""Idempotent database seeding for built-in OpenBench mini benchmarks and starter models."""
from __future__ import annotations

import json
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Benchmark, BenchmarkSample, ModelRecord
from .hf_client import CURATED_FALLBACK_MODELS


BUILTIN_BENCHMARKS = [
    {
        "slug": "general-reasoning-mini",
        "name": "General Reasoning Mini",
        "category": "general_reasoning",
        "file": "general_reasoning_mini.jsonl",
        "description": "Compact 12-item logic, science, and general reasoning smoke-test benchmark (Apache 2.0). Not a full official MMLU/ARC suite.",
        "default_metrics": ["accuracy", "exact_match", "f1", "latency_ms", "throughput_sps"],
    },
    {
        "slug": "math-reasoning-mini",
        "name": "Math Reasoning Mini",
        "category": "math_reasoning",
        "file": "math_reasoning_mini.jsonl",
        "description": "Compact 10-item arithmetic and algebra smoke-test benchmark (Apache 2.0). Not a full official GSM8K score.",
        "default_metrics": ["accuracy", "exact_match", "latency_ms", "throughput_sps"],
    },
    {
        "slug": "qa-reading-mini",
        "name": "Reading Comprehension Mini",
        "category": "reading_comprehension",
        "file": "qa_reading_mini.jsonl",
        "description": "Compact 8-item extractive reading comprehension benchmark (Apache 2.0). Inspired by SQuAD format.",
        "default_metrics": ["exact_match", "f1", "precision", "recall", "rouge_l", "latency_ms"],
    },
    {
        "slug": "coding-basics-mini",
        "name": "Coding Basics Mini",
        "category": "coding",
        "file": "coding_basics_mini.jsonl",
        "description": "Compact 8-item programming knowledge benchmark (Apache 2.0). Uses normalized match checks (no unsafe arbitrary code execution).",
        "default_metrics": ["pass_at_1", "latency_ms", "throughput_sps"],
    },
]


def seed_initial_data(db: Session) -> None:
    settings = get_settings()

    # Seed curated starter models
    for m in CURATED_FALLBACK_MODELS:
        exists = db.query(ModelRecord).filter(ModelRecord.repo_id == m["repo_id"]).first()
        if not exists:
            db.add(ModelRecord(
                repo_id=m["repo_id"],
                name=m["name"],
                provider=m["provider"],
                architecture=m["architecture"],
                task=m["task"],
                license=m["license"],
                revision=m["revision"],
                parameter_count=m.get("parameter_count"),
                context_window=m.get("context_window"),
                languages=m.get("languages", []),
                tags=m.get("tags", []),
                model_card_summary=m.get("model_card_summary", ""),
                source_url=m.get("source_url", ""),
                downloads=m.get("downloads"),
                likes=m.get("likes"),
            ))

    # Seed built-in mini benchmarks from JSONL files
    for meta in BUILTIN_BENCHMARKS:
        existing = db.query(Benchmark).filter(Benchmark.slug == meta["slug"]).first()
        if existing:
            continue
        path = settings.benchmarks_dir / meta["file"]
        if not path.exists():
            continue
        rows = []
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rows.append(json.loads(line))
        bench = Benchmark(
            slug=meta["slug"],
            name=meta["name"],
            category=meta["category"],
            version="1.0.0",
            description=meta["description"],
            license="apache-2.0",
            source_type="openbench_mini",
            source_reference=f"benchmarks/{meta['file']}",
            default_metrics=meta["default_metrics"],
            sample_count=len(rows),
            is_official=False,
            created_by="openbench-ai",
        )
        db.add(bench)
        db.flush()
        for idx, row in enumerate(rows):
            db.add(BenchmarkSample(
                benchmark_id=bench.id,
                external_id=str(row.get("id") or f"{meta['slug']}-{idx+1}"),
                prompt=str(row["prompt"]),
                expected_output=str(row["expected_output"]),
                category=str(row.get("category") or meta["category"]),
                language=str(row.get("language") or "en"),
            ))

    db.commit()
