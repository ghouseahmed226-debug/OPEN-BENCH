---
title: OpenBench AI
emoji: 🧠
colorFrom: blue
colorTo: purple
sdk: docker
app_port: 7860
pinned: true
license: apache-2.0
---

# OpenBench AI

**Measure Intelligence. Compare Models. Advance Open AI.**

OpenBench AI is an open-source LLM benchmarking, evaluation, and reproducibility platform built for the Hugging Face ecosystem.

- **GitHub Repository:** https://github.com/ghouseahmed226-debug/OPEN-BENCH
- **Hugging Face Maintainer:** https://huggingface.co/ghouseahmed
- **License:** Apache 2.0

## Key Features

- **Hugging Face Model Discovery:** Live search and metadata import from the Hugging Face Hub API, with curated offline fallback.
- **Reusable Metric Registry:** Accuracy, Exact Match, Precision, Recall, Token F1, ROUGE-L, smoothed BLEU, Lexical Cosine Similarity, Pass@1, Latency, Throughput, and Tokens/s — with task-compatibility validation.
- **OpenBench Reproducibility Passport:** Every evaluation emits a downloadable JSON record with model/dataset revisions, seed, config, metrics, and SHA-256 integrity digests (`GET /api/v1/evaluations/{id}/passport`).
- **Bias & Evaluation Quality Detector:** Automatically flags small sample sizes, duplicates, missing labels, class imbalance, language gaps, potential leakage, and misleading metrics.
- **Grounded Research Insights:** Structured strengths, weaknesses, and warnings linked directly to measured run fields.
- **Model Comparison Studio & Transparent Leaderboards:** Side-by-side comparisons with config mismatch warnings and strict separation of `sample_demo` vs. live `openbench_community` runs.
- **Custom Benchmark Builder & Community Portal:** Validate and publish JSONL benchmarks; queue community proposals without overwriting trusted results.
- **Report Export:** Markdown, JSON, and CSV exports for every evaluation run.

## Architecture

```
OPEN-BENCH/
├── apps/
│   ├── api/                 # FastAPI backend + SQLAlchemy 2.0 ORM
│   └── web/                 # Next.js 15 + TypeScript + Tailwind + Recharts UI
├── packages/
│   ├── metrics/             # Task-validated metric registry
│   ├── evaluation-core/     # Reproducibility passports & statistical CIs
│   └── benchmark-engine/    # Schema validation & bias detection
├── benchmarks/              # Apache-2.0 starter mini benchmarks (JSONL)
├── tests/                   # Pytest unit & full vertical-slice tests
├── docs/                    # Architecture, methodology, deployment docs
├── Dockerfile               # HF Spaces Docker runtime (port 7860)
└── docker-compose.yml       # Local API + PostgreSQL + Redis stack
```

## Quick Start (Local)

### 1. Backend API (FastAPI)

```bash
pip install -r apps/api/requirements.txt
uvicorn apps.api.app.main:app --reload --port 8000
```

Interactive OpenAPI docs: http://localhost:8000/docs

### 2. Frontend UI (Next.js)

```bash
cd apps/web
npm install
npm run dev
```

Dashboard: http://localhost:3000

### 3. Run Tests

```bash
python -m pytest -v tests/
```

## Honest Execution Modes

- `simulated_demo` (default when no GPU or `HF_TOKEN` is configured): deterministic smoke-test predictions to verify the full pipeline end-to-end without paid hardware. Clearly labelled in UI, leaderboards, passports, and reports.
- `hf_inference`: real Hugging Face Inference API execution when `HF_INFERENCE_ENABLED=true` and `HF_TOKEN` is set in environment variables (never commit tokens).

## Publishing to GitHub & Hugging Face Spaces

```bash
git init
git add .
git commit -m "feat: OpenBench AI v1.0 initial working vertical slice"
git branch -M main
git remote add origin https://github.com/ghouseahmed226-debug/OPEN-BENCH.git
git push -u origin main
```

For Hugging Face Spaces (Docker SDK, port `7860`), push this repository to `https://huggingface.co/spaces/ghouseahmed/openbench-ai` (or configure the optional GitHub Actions sync workflow with an `HF_TOKEN` repository secret).
