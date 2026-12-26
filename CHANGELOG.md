# Changelog

All notable changes to OpenBench AI are documented in this file.

## [1.0.0] - 2026-12-26

### Added
- **Core Packages (`packages/`):**
  - Reusable metric registry (`packages/metrics/registry.py`) with 12 documented metrics and task-compatibility validation.
  - OpenBench Reproducibility Passport (`packages/evaluation-core/passport.py`) with SHA-256 canonical digests and tamper verification.
  - Statistical confidence interval utilities (`packages/evaluation-core/stats.py`) including Wilson 95% binomial CI and bootstrap percentile CI.
  - Dataset schema validator and bias/quality warning detector (`packages/benchmark-engine/`).
- **FastAPI Backend (`apps/api/`):**
  - SQLAlchemy 2.0 ORM supporting SQLite (zero-config local) and PostgreSQL (production).
  - Automatic idempotent seeding of 6 starter models and 4 Apache-2.0 mini benchmarks.
  - Hugging Face Hub API live model discovery with curated offline fallback.
  - PBKDF2-SHA256 authentication and HMAC-SHA256 bearer tokens.
  - Smart evaluation router separating `simulated_demo` smoke tests from `hf_inference` runs.
  - Grounded research insights engine, side-by-side comparison matrix with config-mismatch warnings, tier-separated leaderboards, custom JSONL benchmark builder, quarantined community submissions, and Markdown/JSON/CSV report exports.
- **Next.js 15 Frontend (`apps/web/`):**
  - 10-section responsive research dashboard with dark/light theme support, Recharts comparisons, passport verification, custom benchmark creation, and report downloads.
- **Infrastructure & CI:**
  - `Dockerfile` targeting Hugging Face Spaces (`0.0.0.0:7860`).
  - `docker-compose.yml` for local API + PostgreSQL + Redis.
  - GitHub Actions CI workflow (`.github/workflows/ci.yml`).
  - Full open-source documentation (`README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `LICENSE`, `docs/DEPLOYMENT.md`, `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`).
