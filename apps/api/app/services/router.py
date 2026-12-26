"""Smart Evaluation Router: picks a safe execution strategy based on configuration & hardware."""
from __future__ import annotations

from typing import Any
from ..config import get_settings


def route_execution_strategy(requested_mode: str = "auto", model_repo_id: str = "") -> dict[str, Any]:
    """Select an execution mode without silently downloading huge models or exposing tokens."""
    settings = get_settings()
    has_hf_token = bool(settings.hf_token)
    hf_inf_ready = settings.hf_inference_enabled and has_hf_token

    if requested_mode == "hf_inference":
        if hf_inf_ready:
            return {
                "mode": "hf_inference",
                "result_tier": "openbench_community",
                "reason": "Hugging Face Inference API is explicitly enabled with a configured token.",
            }
        return {
            "mode": "simulated_demo",
            "result_tier": "sample_demo",
            "reason": (
                "HF_INFERENCE_ENABLED or HF_TOKEN is not configured. Falling back safely to "
                "explicitly labelled simulated_demo mode."
            ),
        }

    if requested_mode == "simulated_demo":
        return {
            "mode": "simulated_demo",
            "result_tier": "sample_demo",
            "reason": "User explicitly requested lightweight deterministic simulated_demo mode.",
        }

    # auto mode
    if hf_inf_ready:
        return {
            "mode": "hf_inference",
            "result_tier": "openbench_community",
            "reason": f"Auto-selected Hugging Face Inference API for {model_repo_id}.",
        }
    return {
        "mode": "simulated_demo",
        "result_tier": "sample_demo",
        "reason": (
            "No local GPU or configured HF_TOKEN detected. Using deterministic simulated_demo mode "
            "so the full evaluation pipeline can be verified without paid hardware."
        ),
    }
