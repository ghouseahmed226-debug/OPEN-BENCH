"""OpenBench Reproducibility Passport generation and metadata integrity verification."""
from __future__ import annotations

import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from typing import Any


def canonical_sha256(payload: Any) -> str:
    """Compute a deterministic SHA-256 hex digest of a JSON-serializable object."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_reproducibility_passport(
    *,
    evaluation_id: str,
    model_repo: str,
    model_revision: str,
    dataset_repo: str,
    dataset_revision: str,
    benchmark_version: str,
    execution_mode: str,
    generation_params: dict[str, Any],
    random_seed: int,
    metrics: dict[str, Any],
    sample_count: int,
    execution_status: str,
    limitations: list[str] | None = None,
    config_payload: dict[str, Any] | None = None,
    samples_payload: list[dict[str, Any]] | None = None,
    code_version: str = "1.0.0",
) -> dict[str, Any]:
    """Create a structured OpenBench Reproducibility Passport with integrity digests.

    Note: Digests verify internal consistency of stored metadata and artifacts.
    They do NOT cryptographically attest that an external remote host ran the computation.
    """
    software_versions = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "openbench_eval_core": code_version,
    }
    hardware_info = {
        "architecture": platform.machine(),
        "processor": platform.processor() or "unknown",
        "os": platform.system(),
    }

    config_hash = canonical_sha256(config_payload or generation_params)
    dataset_hash = canonical_sha256(samples_payload) if samples_payload is not None else None
    results_hash = canonical_sha256(metrics)

    core_body: dict[str, Any] = {
        "passport_schema_version": "1.0",
        "evaluation_id": evaluation_id,
        "model_repository": model_repo,
        "model_revision": model_revision,
        "dataset_repository": dataset_repo,
        "dataset_revision": dataset_revision,
        "benchmark_version": benchmark_version,
        "evaluation_script_version": code_version,
        "execution_mode": execution_mode,
        "software_versions": software_versions,
        "hardware_information": hardware_info,
        "generation_parameters": generation_params,
        "random_seed": random_seed,
        "evaluation_date": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics,
        "dataset_sample_count": sample_count,
        "execution_status": execution_status,
        "known_limitations": limitations or [
            "Digest verifies stored record integrity only; it does not attest remote execution."
        ],
        "hashes": {
            "config_sha256": config_hash,
            "dataset_sha256": dataset_hash,
            "results_sha256": results_hash,
        },
    }
    core_body["passport_sha256"] = canonical_sha256(core_body)
    return core_body


def verify_passport(passport: dict[str, Any]) -> dict[str, Any]:
    """Verify the SHA-256 integrity of a stored Reproducibility Passport."""
    if not isinstance(passport, dict) or "passport_sha256" not in passport:
        return {"valid": False, "reason": "Missing passport_sha256 digest field."}

    claimed = passport.get("passport_sha256")
    copy_without_sig = {k: v for k, v in passport.items() if k != "passport_sha256"}
    recomputed = canonical_sha256(copy_without_sig)

    hashes = passport.get("hashes") or {}
    results_match = (
        hashes.get("results_sha256") == canonical_sha256(passport.get("metrics", {}))
        if "results_sha256" in hashes
        else None
    )

    valid = (claimed == recomputed) and (results_match is not False)
    return {
        "valid": valid,
        "claimed_sha256": claimed,
        "recomputed_sha256": recomputed,
        "results_hash_valid": results_match,
        "note": (
            "Integrity check confirms stored metadata has not been altered since passport generation. "
            "It does not cryptographically prove execution on third-party hardware."
        ),
    }
