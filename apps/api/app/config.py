"""Application settings loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "OpenBench AI"
    app_version: str = "1.0.0"
    app_env: str = "development"
    secret_key: str = "openbench-dev-secret-change-in-production"
    cors_origins: str = "http://localhost:3000,http://localhost:7860,http://127.0.0.1:3000,http://127.0.0.1:7860"

    database_url: str = f"sqlite:///{(ROOT_DIR / 'openbench.db').as_posix()}"
    hf_token: str = ""
    hf_inference_enabled: bool = False
    max_local_model_size_mb: int = 1500
    enable_trust_remote_code: bool = False
    max_upload_size_mb: int = 10
    default_sample_limit: int = 50
    benchmarks_dir: Path = ROOT_DIR / "benchmarks"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
