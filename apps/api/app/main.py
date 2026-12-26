"""OpenBench AI FastAPI application entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import SessionLocal, init_db
from .routers import auth, benchmarks, evaluations, health, models
from .routers.platform import compare_router, community_router, insights_router, leaderboard_router
from .services.seed import seed_initial_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


settings = get_settings()

app = FastAPI(
    title="OpenBench AI API",
    description=(
        "Measure Intelligence. Compare Models. Advance Open AI. "
        "Open-source LLM benchmarking, evaluation, and reproducibility platform."
    ),
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(models.router)
app.include_router(benchmarks.router)
app.include_router(evaluations.router)
app.include_router(compare_router)
app.include_router(leaderboard_router)
app.include_router(insights_router)
app.include_router(community_router)


@app.get("/")
def root() -> dict:
    return {
        "name": settings.app_name,
        "tagline": "Measure Intelligence. Compare Models. Advance Open AI.",
        "version": settings.app_version,
        "docs_url": "/docs",
        "health_url": "/api/v1/health",
    }
