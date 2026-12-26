# OpenBench AI — Roadmap

## v1.0 (Current)
- Working end-to-end vertical slice (FastAPI + SQLAlchemy + Next.js 15 + Recharts).
- Live Hugging Face Hub discovery with offline curated fallback.
- Task-validated metric registry, Wilson/bootstrap CIs, bias detection, and SHA-256 Reproducibility Passports.
- Transparent tier separation (`sample_demo` vs `openbench_community` vs `official`).
- Docker & Hugging Face Spaces configuration.

## v1.1 (Near-Term)
- Optional local PyTorch/Transformers CPU adapter for compact models (`google/flan-t5-small`, `HuggingFaceTB/SmolLM2-360M-Instruct`).
- Alembic migration scripts for PostgreSQL production upgrades.
- Vitest + Playwright frontend E2E suite in CI.
- Citation-ready BibTeX/APA experiment export and PDF report rendering.

## v1.2 (Ecosystem Growth)
- Sandboxed code execution backend for HumanEval/MBPP-style unit testing.
- Celery + Redis async background job queue for large benchmark suites.
- Hugging Face Datasets Hub direct loader with revision pinning.
- Community peer-review workflow with reviewer roles and moderation audit trails.
