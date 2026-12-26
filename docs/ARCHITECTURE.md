# OpenBench AI — Architecture

```
                         ┌───────────────────────────┐
                         │   Next.js 15 Web Client   │
                         │  (React 19, Tailwind 4,   │
                         │    Recharts, TypeScript)  │
                         └─────────────┬─────────────┘
                                       │ REST / JSON
                                       ▼
                         ┌───────────────────────────┐
                         │     FastAPI Backend       │
                         │  (/api/v1/* + OpenAPI)    │
                         └───────┬───────────┬───────┘
                                 │           │
         ┌───────────────────────┘           └───────────────────────┐
         ▼                                                           ▼
┌──────────────────────────────┐                         ┌────────────────────────┐
│   Core Python Packages       │                         │  Persistence & Hub     │
│ - packages/metrics           │                         │ - SQLAlchemy 2.0 ORM   │
│ - packages/evaluation-core   │                         │   (SQLite / Postgres)  │
│ - packages/benchmark-engine  │                         │ - Hugging Face Hub API │
└──────────────────────────────┘                         │ - HF Inference API     │
                                                         └────────────────────────┘
```

## Security Boundaries
- `trust_remote_code` is strictly disabled by default.
- External model repositories and uploaded JSONL samples are treated as untrusted data.
- Community submissions are stored as `pending_review` and cannot overwrite trusted benchmark records.
- Tokens (`HF_TOKEN`, `SECRET_KEY`) are read only from environment variables or Hugging Face Space Secrets.
