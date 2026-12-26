"""Evaluation core: reproducibility passports and statistical confidence helpers."""
from .passport import build_reproducibility_passport, canonical_sha256, verify_passport
from .stats import bootstrap_mean_ci, wilson_confidence_interval

__all__ = [
    "build_reproducibility_passport",
    "canonical_sha256",
    "verify_passport",
    "wilson_confidence_interval",
    "bootstrap_mean_ci",
]
