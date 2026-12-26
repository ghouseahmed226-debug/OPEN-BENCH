# Deployment Guide — OpenBench AI

## Docker (Local & Production)
```bash
docker build -t openbench-ai:1.0 .
docker run -p 7860:7860 openbench-ai:1.0
```

Or with PostgreSQL + Redis:
```bash
docker compose up --build
```

## Hugging Face Spaces
- Space owner: `ghouseahmed`
- SDK: `docker`
- App port: `7860` (`0.0.0.0:7860`)
- Healthcheck: `GET /api/v1/health`

Optional Space Secrets (Settings → Variables and secrets):
- `HF_TOKEN`: Hugging Face access token for higher Hub API rate limits or Inference API calls.
- `HF_INFERENCE_ENABLED`: set to `true` to allow live Inference API runs.
- `SECRET_KEY`: strong random string for signing auth tokens.
