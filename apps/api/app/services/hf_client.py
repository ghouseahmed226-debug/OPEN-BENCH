"""Hugging Face Hub API integration with safe metadata parsing and graceful offline fallback."""
from __future__ import annotations

from typing import Any
import httpx

from ..config import get_settings

HF_API_BASE = "https://huggingface.co/api"

# Curated fallback metadata used only when Hugging Face Hub is unreachable.
CURATED_FALLBACK_MODELS: list[dict[str, Any]] = [
    {
        "repo_id": "HuggingFaceTB/SmolLM2-360M-Instruct",
        "name": "SmolLM2-360M-Instruct",
        "provider": "HuggingFaceTB",
        "architecture": "LlamaForCausalLM",
        "task": "text-generation",
        "license": "apache-2.0",
        "revision": "main",
        "parameter_count": "360M",
        "context_window": 8192,
        "languages": ["en"],
        "tags": ["text-generation", "instruct", "small-llm", "apache-2.0"],
        "model_card_summary": "Compact 360M parameter instruction-tuned model suitable for lightweight CPU/edge experiments.",
        "source_url": "https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct",
        "downloads": None,
        "likes": None,
        "source": "curated_fallback",
    },
    {
        "repo_id": "Qwen/Qwen2.5-0.5B-Instruct",
        "name": "Qwen2.5-0.5B-Instruct",
        "provider": "Qwen",
        "architecture": "Qwen2ForCausalLM",
        "task": "text-generation",
        "license": "apache-2.0",
        "revision": "main",
        "parameter_count": "0.5B",
        "context_window": 32768,
        "languages": ["en", "zh", "multilingual"],
        "tags": ["text-generation", "instruct", "multilingual", "apache-2.0"],
        "model_card_summary": "Small instruction-tuned Qwen 2.5 model supporting multilingual text generation and structured tasks.",
        "source_url": "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct",
        "downloads": None,
        "likes": None,
        "source": "curated_fallback",
    },
    {
        "repo_id": "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
        "name": "TinyLlama-1.1B-Chat-v1.0",
        "provider": "TinyLlama",
        "architecture": "LlamaForCausalLM",
        "task": "text-generation",
        "license": "apache-2.0",
        "revision": "main",
        "parameter_count": "1.1B",
        "context_window": 2048,
        "languages": ["en"],
        "tags": ["text-generation", "chat", "apache-2.0"],
        "model_card_summary": "1.1B parameter chat-tuned Llama architecture model useful for baseline comparison on constrained hardware.",
        "source_url": "https://huggingface.co/TinyLlama/TinyLlama-1.1B-Chat-v1.0",
        "downloads": None,
        "likes": None,
        "source": "curated_fallback",
    },
    {
        "repo_id": "meta-llama/Llama-3.2-1B-Instruct",
        "name": "Llama-3.2-1B-Instruct",
        "provider": "meta-llama",
        "architecture": "LlamaForCausalLM",
        "task": "text-generation",
        "license": "llama3.2",
        "revision": "main",
        "parameter_count": "1B",
        "context_window": 131072,
        "languages": ["en", "multilingual"],
        "tags": ["text-generation", "gated", "instruct"],
        "model_card_summary": "Compact instruction-tuned Llama 3.2 model (gated access; requires accepting license on Hugging Face).",
        "source_url": "https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct",
        "downloads": None,
        "likes": None,
        "source": "curated_fallback",
    },
    {
        "repo_id": "google/flan-t5-small",
        "name": "flan-t5-small",
        "provider": "google",
        "architecture": "T5ForConditionalGeneration",
        "task": "text2text-generation",
        "license": "apache-2.0",
        "revision": "main",
        "parameter_count": "80M",
        "context_window": 512,
        "languages": ["en"],
        "tags": ["text2text-generation", "seq2seq", "apache-2.0"],
        "model_card_summary": "Instruction-tuned encoder-decoder model (~80M parameters) for lightweight QA and reasoning experiments.",
        "source_url": "https://huggingface.co/google/flan-t5-small",
        "downloads": None,
        "likes": None,
        "source": "curated_fallback",
    },
    {
        "repo_id": "google/gemma-2-2b-it",
        "name": "gemma-2-2b-it",
        "provider": "google",
        "architecture": "Gemma2ForCausalLM",
        "task": "text-generation",
        "license": "gemma",
        "revision": "main",
        "parameter_count": "2B",
        "context_window": 8192,
        "languages": ["en"],
        "tags": ["text-generation", "instruct", "gated"],
        "model_card_summary": "Instruction-tuned Gemma 2 model (2B parameters; requires accepting license terms on Hugging Face).",
        "source_url": "https://huggingface.co/google/gemma-2-2b-it",
        "downloads": None,
        "likes": None,
        "source": "curated_fallback",
    },
]


def _extract_license(tags: list[str], card_data: dict[str, Any] | None) -> str:
    if isinstance(card_data, dict) and card_data.get("license"):
        return str(card_data["license"])
    for tag in tags:
        if tag.startswith("license:"):
            return tag.split(":", 1)[1]
    return "unknown"


def _extract_languages(tags: list[str], card_data: dict[str, Any] | None) -> list[str]:
    if isinstance(card_data, dict) and card_data.get("language"):
        lang = card_data["language"]
        return [str(x) for x in lang] if isinstance(lang, list) else [str(lang)]
    langs = [tag for tag in tags if len(tag) == 2 and tag.isalpha() and tag.islower()]
    return sorted(set(langs))[:10]


def _normalize_hf_model(raw: dict[str, Any]) -> dict[str, Any]:
    repo_id = str(raw.get("id") or raw.get("modelId") or "")
    provider = repo_id.split("/", 1)[0] if "/" in repo_id else "community"
    name = repo_id.split("/", 1)[1] if "/" in repo_id else repo_id
    tags = [str(t) for t in (raw.get("tags") or [])]
    card_data = raw.get("cardData") if isinstance(raw.get("cardData"), dict) else {}
    config = raw.get("config") if isinstance(raw.get("config"), dict) else {}
    architectures = config.get("architectures") or []
    architecture = str(architectures[0]) if architectures else "unknown"
    safetensors = raw.get("safetensors") if isinstance(raw.get("safetensors"), dict) else {}
    total_params = safetensors.get("total")
    param_str = None
    if isinstance(total_params, (int, float)) and total_params > 0:
        if total_params >= 1e9:
            param_str = f"{total_params / 1e9:.2f}B"
        elif total_params >= 1e6:
            param_str = f"{total_params / 1e6:.0f}M"
        else:
            param_str = str(int(total_params))

    return {
        "repo_id": repo_id,
        "name": name,
        "provider": provider,
        "architecture": architecture,
        "task": str(raw.get("pipeline_tag") or "text-generation"),
        "license": _extract_license(tags, card_data),
        "revision": str(raw.get("sha") or "main"),
        "parameter_count": param_str,
        "context_window": config.get("max_position_embeddings") if isinstance(config.get("max_position_embeddings"), int) else None,
        "languages": _extract_languages(tags, card_data),
        "tags": tags[:25],
        "model_card_summary": f"Hugging Face model repository {repo_id}. Verify access, license, and hardware requirements before local execution.",
        "source_url": f"https://huggingface.co/{repo_id}",
        "downloads": raw.get("downloads"),
        "likes": raw.get("likes"),
        "source": "huggingface_hub_live",
        "gated": bool(raw.get("gated")),
    }


def search_hf_models(
    query: str = "",
    task: str | None = None,
    limit: int = 12,
    sort: str = "downloads",
) -> dict[str, Any]:
    """Query the public Hugging Face Hub API; fall back cleanly if offline."""
    settings = get_settings()
    headers: dict[str, str] = {"Accept": "application/json"}
    if settings.hf_token:
        headers["Authorization"] = f"Bearer {settings.hf_token}"

    params: dict[str, Any] = {
        "limit": min(max(limit, 1), 50),
        "sort": sort,
        "direction": -1,
    }
    if query.strip():
        params["search"] = query.strip()
    if task and task.strip():
        params["filter"] = task.strip()

    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(f"{HF_API_BASE}/models", params=params, headers=headers)
            resp.raise_for_status()
            items = resp.json()
        return {
            "source": "huggingface_hub_live",
            "live": True,
            "query": query,
            "results": [_normalize_hf_model(item) for item in items if isinstance(item, dict)],
        }
    except Exception as exc:
        q = query.strip().lower()
        filtered = [
            m for m in CURATED_FALLBACK_MODELS
            if (not q or q in m["repo_id"].lower() or q in m["provider"].lower() or any(q in t for t in m["tags"]))
            and (not task or m["task"] == task)
        ]
        return {
            "source": "curated_fallback",
            "live": False,
            "query": query,
            "warning": f"Hugging Face Hub API unavailable ({type(exc).__name__}); showing curated fallback catalog.",
            "results": filtered[:limit],
        }


def fetch_hf_model_metadata(repo_id: str, revision: str = "main") -> dict[str, Any]:
    """Fetch full metadata for a specific Hugging Face Hub model repository."""
    settings = get_settings()
    headers: dict[str, str] = {"Accept": "application/json"}
    if settings.hf_token:
        headers["Authorization"] = f"Bearer {settings.hf_token}"

    url = f"{HF_API_BASE}/models/{repo_id}"
    if revision and revision != "main":
        url = f"{url}/revision/{revision}"

    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url, headers=headers)
            resp.raise_for_status()
            raw = resp.json()
        normalized = _normalize_hf_model(raw)
        normalized["files"] = [
            s.get("rfilename") for s in (raw.get("siblings") or []) if isinstance(s, dict) and s.get("rfilename")
        ][:40]
        return normalized
    except Exception as exc:
        for m in CURATED_FALLBACK_MODELS:
            if m["repo_id"].lower() == repo_id.lower():
                item = dict(m)
                item["warning"] = f"Live Hub fetch unavailable ({type(exc).__name__}); using curated metadata."
                return item
        return {
            "repo_id": repo_id,
            "name": repo_id.split("/", 1)[-1],
            "provider": repo_id.split("/", 1)[0] if "/" in repo_id else "community",
            "architecture": "unknown",
            "task": "text-generation",
            "license": "unknown",
            "revision": revision,
            "parameter_count": None,
            "context_window": None,
            "languages": [],
            "tags": [],
            "model_card_summary": f"Metadata placeholder for {repo_id}. Live Hub lookup failed ({type(exc).__name__}).",
            "source_url": f"https://huggingface.co/{repo_id}",
            "downloads": None,
            "likes": None,
            "source": "offline_placeholder",
            "warning": f"Could not reach Hugging Face Hub ({type(exc).__name__}).",
        }
