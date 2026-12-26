"""Reusable, documented metric registry with task-compatibility validation."""
from __future__ import annotations

import math
import re
import string
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any, Callable


def _normalize_text(text: str) -> str:
    """Lowercase, strip punctuation, articles, and extra whitespace for QA/EM normalization."""
    text = str(text or "").lower()
    text = text.translate(str.maketrans("", "", string.punctuation))
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _tokenize(text: str) -> list[str]:
    norm = _normalize_text(text)
    return norm.split() if norm else []


def _lcs_length(a: list[str], b: list[str]) -> int:
    if not a or not b:
        return 0
    m, n = len(a), len(b)
    prev = [0] * (n + 1)
    for i in range(1, m + 1):
        curr = [0] * (n + 1)
        ai = a[i - 1]
        for j in range(1, n + 1):
            if ai == b[j - 1]:
                curr[j] = prev[j - 1] + 1
            else:
                curr[j] = prev[j] if prev[j] >= curr[j - 1] else curr[j - 1]
        prev = curr
    return prev[n]


@dataclass(frozen=True)
class MetricDefinition:
    key: str
    name: str
    category: str
    unit: str
    higher_is_better: bool
    compatible_tasks: list[str]
    definition: str
    calculation_method: str
    input_requirements: str
    output_format: str
    limitations: str
    reference: str


@dataclass
class MetricResult:
    key: str
    name: str
    value: float
    unit: str
    higher_is_better: bool
    sample_count: int
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_exact_match(predictions: list[str], references: list[str]) -> float:
    if not predictions or len(predictions) != len(references):
        raise ValueError("predictions and references must be non-empty and equal length")
    matches = sum(
        1 for p, r in zip(predictions, references) if _normalize_text(p) == _normalize_text(r)
    )
    return round(matches / len(predictions), 6)


def compute_accuracy(predictions: list[str], references: list[str]) -> float:
    return compute_exact_match(predictions, references)


def compute_token_f1_prf(predictions: list[str], references: list[str]) -> tuple[float, float, float]:
    if not predictions or len(predictions) != len(references):
        raise ValueError("predictions and references must be non-empty and equal length")
    precisions: list[float] = []
    recalls: list[float] = []
    f1s: list[float] = []
    for pred, ref in zip(predictions, references):
        p_toks = _tokenize(pred)
        r_toks = _tokenize(ref)
        if not p_toks and not r_toks:
            precisions.append(1.0)
            recalls.append(1.0)
            f1s.append(1.0)
            continue
        if not p_toks or not r_toks:
            precisions.append(0.0)
            recalls.append(0.0)
            f1s.append(0.0)
            continue
        common = Counter(p_toks) & Counter(r_toks)
        overlap = sum(common.values())
        if overlap == 0:
            precisions.append(0.0)
            recalls.append(0.0)
            f1s.append(0.0)
            continue
        p = overlap / len(p_toks)
        r = overlap / len(r_toks)
        precisions.append(p)
        recalls.append(r)
        f1s.append((2 * p * r) / (p + r))
    n = len(predictions)
    return round(sum(precisions) / n, 6), round(sum(recalls) / n, 6), round(sum(f1s) / n, 6)


def compute_rouge_l(predictions: list[str], references: list[str]) -> float:
    if not predictions or len(predictions) != len(references):
        raise ValueError("predictions and references must be non-empty and equal length")
    scores: list[float] = []
    for pred, ref in zip(predictions, references):
        p_toks = _tokenize(pred)
        r_toks = _tokenize(ref)
        if not p_toks and not r_toks:
            scores.append(1.0)
            continue
        if not p_toks or not r_toks:
            scores.append(0.0)
            continue
        lcs = _lcs_length(p_toks, r_toks)
        if lcs == 0:
            scores.append(0.0)
            continue
        prec = lcs / len(p_toks)
        rec = lcs / len(r_toks)
        scores.append((2 * prec * rec) / (prec + rec))
    return round(sum(scores) / len(scores), 6)


def compute_bleu(predictions: list[str], references: list[str], max_n: int = 4) -> float:
    """Corpus-level smoothed BLEU (add-epsilon smoothing for short outputs)."""
    if not predictions or len(predictions) != len(references):
        raise ValueError("predictions and references must be non-empty and equal length")
    pred_len = 0
    ref_len = 0
    clipped_counts = [0] * max_n
    total_counts = [0] * max_n

    for pred, ref in zip(predictions, references):
        p_toks = _tokenize(pred)
        r_toks = _tokenize(ref)
        pred_len += len(p_toks)
        ref_len += len(r_toks)
        for n in range(1, max_n + 1):
            p_ngrams = Counter(tuple(p_toks[i : i + n]) for i in range(max(0, len(p_toks) - n + 1)))
            r_ngrams = Counter(tuple(r_toks[i : i + n]) for i in range(max(0, len(r_toks) - n + 1)))
            total_counts[n - 1] += sum(p_ngrams.values())
            clipped_counts[n - 1] += sum((p_ngrams & r_ngrams).values())

    if pred_len == 0:
        return 0.0
    bp = 1.0 if pred_len > ref_len else math.exp(1.0 - (ref_len / pred_len))
    log_prec_sum = 0.0
    used_orders = 0
    for n in range(max_n):
        if total_counts[n] == 0:
            continue
        # Smoothing prevents zeroing the entire score on short phrases.
        prec = (clipped_counts[n] + 1.0) / (total_counts[n] + 1.0)
        log_prec_sum += math.log(prec)
        used_orders += 1
    if used_orders == 0:
        return 0.0
    return round(bp * math.exp(log_prec_sum / used_orders), 6)


def compute_semantic_similarity(predictions: list[str], references: list[str]) -> float:
    """Cosine similarity over token frequency vectors (lightweight, deterministic fallback when embeddings aren't loaded)."""
    if not predictions or len(predictions) != len(references):
        raise ValueError("predictions and references must be non-empty and equal length")
    sims: list[float] = []
    for pred, ref in zip(predictions, references):
        c1 = Counter(_tokenize(pred))
        c2 = Counter(_tokenize(ref))
        if not c1 and not c2:
            sims.append(1.0)
            continue
        if not c1 or not c2:
            sims.append(0.0)
            continue
        common = set(c1.keys()) & set(c2.keys())
        dot = sum(c1[k] * c2[k] for k in common)
        n1 = math.sqrt(sum(v * v for v in c1.values()))
        n2 = math.sqrt(sum(v * v for v in c2.values()))
        sims.append(dot / (n1 * n2) if n1 and n2 else 0.0)
    return round(sum(sims) / len(sims), 6)


def compute_pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased pass@k estimator from Chen et al. (2021), 'Evaluating Large Language Models Trained on Code'."""
    if k <= 0 or n <= 0 or k > n:
        return 0.0
    if n - c < k:
        return 1.0
    prod = 1.0
    for i in range(n - c + 1, n + 1):
        prod *= 1.0 - (k / i)
    return round(1.0 - prod, 6)


ALL_TASKS = [
    "general_reasoning",
    "math_reasoning",
    "coding",
    "reading_comprehension",
    "question_answering",
    "summarization",
    "instruction_following",
    "factual_consistency",
    "multilingual",
    "robustness",
    "structured_output",
    "logical_reasoning",
]

METRIC_REGISTRY: dict[str, MetricDefinition] = {
    "accuracy": MetricDefinition(
        key="accuracy",
        name="Accuracy",
        category="correctness",
        unit="ratio",
        higher_is_better=True,
        compatible_tasks=[
            "general_reasoning", "math_reasoning", "question_answering",
            "reading_comprehension", "logical_reasoning", "multilingual",
            "robustness", "factual_consistency",
        ],
        definition="Fraction of model predictions that match the reference label after normalization.",
        calculation_method="correct_predictions / total_samples",
        input_requirements="Equal-length lists of string predictions and ground-truth labels.",
        output_format="Float in [0.0, 1.0]",
        limitations="Sensitive to label formatting and ignores partial correctness.",
        reference="Standard classification/QA evaluation.",
    ),
    "exact_match": MetricDefinition(
        key="exact_match",
        name="Exact Match",
        category="correctness",
        unit="ratio",
        higher_is_better=True,
        compatible_tasks=[
            "question_answering", "reading_comprehension", "math_reasoning",
            "structured_output", "general_reasoning", "logical_reasoning",
        ],
        definition="Strict normalized string match between predicted and expected answers.",
        calculation_method="sum(norm(pred) == norm(ref)) / N",
        input_requirements="Equal-length lists of predictions and reference strings.",
        output_format="Float in [0.0, 1.0]",
        limitations="Penalizes semantically equivalent paraphrases.",
        reference="Rajpurkar et al. (2016), SQuAD.",
    ),
    "precision": MetricDefinition(
        key="precision",
        name="Token Precision",
        category="overlap",
        unit="ratio",
        higher_is_better=True,
        compatible_tasks=[
            "question_answering", "reading_comprehension", "summarization",
            "instruction_following", "factual_consistency",
        ],
        definition="Average fraction of predicted tokens present in the reference answer.",
        calculation_method="mean(|pred ∩ ref| / |pred|)",
        input_requirements="Tokenizable prediction and reference text pairs.",
        output_format="Float in [0.0, 1.0]",
        limitations="Can be inflated by overly short predictions.",
        reference="SQuAD token-level evaluation.",
    ),
    "recall": MetricDefinition(
        key="recall",
        name="Token Recall",
        category="overlap",
        unit="ratio",
        higher_is_better=True,
        compatible_tasks=[
            "question_answering", "reading_comprehension", "summarization",
            "instruction_following", "factual_consistency",
        ],
        definition="Average fraction of reference tokens recovered in the prediction.",
        calculation_method="mean(|pred ∩ ref| / |ref|)",
        input_requirements="Tokenizable prediction and reference text pairs.",
        output_format="Float in [0.0, 1.0]",
        limitations="Can be inflated by verbose predictions.",
        reference="SQuAD token-level evaluation.",
    ),
    "f1": MetricDefinition(
        key="f1",
        name="Token F1",
        category="overlap",
        unit="ratio",
        higher_is_better=True,
        compatible_tasks=[
            "question_answering", "reading_comprehension", "summarization",
            "instruction_following", "factual_consistency", "multilingual",
            "general_reasoning",
        ],
        definition="Harmonic mean of token-level precision and recall averaged over samples.",
        calculation_method="mean(2 * P * R / (P + R))",
        input_requirements="Tokenizable prediction and reference text pairs.",
        output_format="Float in [0.0, 1.0]",
        limitations="Bag-of-words overlap ignores syntax and factual negation.",
        reference="Rajpurkar et al. (2016), SQuAD.",
    ),
    "rouge_l": MetricDefinition(
        key="rouge_l",
        name="ROUGE-L",
        category="generation",
        unit="ratio",
        higher_is_better=True,
        compatible_tasks=["summarization", "question_answering", "reading_comprehension", "instruction_following"],
        definition="Longest Common Subsequence (LCS) based F-measure between prediction and reference.",
        calculation_method="mean(2 * LCS_P * LCS_R / (LCS_P + LCS_R))",
        input_requirements="Text predictions and reference texts.",
        output_format="Float in [0.0, 1.0]",
        limitations="Lexical overlap metric; does not capture semantic equivalence.",
        reference="Lin (2004), ROUGE.",
    ),
    "bleu": MetricDefinition(
        key="bleu",
        name="BLEU (Smoothed)",
        category="generation",
        unit="ratio",
        higher_is_better=True,
        compatible_tasks=["summarization", "multilingual", "instruction_following"],
        definition="Corpus-level n-gram precision with brevity penalty and add-1 smoothing.",
        calculation_method="BP * exp(mean(log(p_n))) for n=1..4",
        input_requirements="Text predictions and reference texts.",
        output_format="Float in [0.0, 1.0]",
        limitations="Poor correlation with human judgment on open-ended creative tasks.",
        reference="Papineni et al. (2002), BLEU.",
    ),
    "semantic_similarity": MetricDefinition(
        key="semantic_similarity",
        name="Lexical Cosine Similarity",
        category="similarity",
        unit="ratio",
        higher_is_better=True,
        compatible_tasks=[
            "question_answering", "summarization", "factual_consistency",
            "instruction_following", "multilingual",
        ],
        definition="Deterministic cosine similarity of token frequency vectors between prediction and reference.",
        calculation_method="cos(tf(pred), tf(ref))",
        input_requirements="Prediction and reference text pairs.",
        output_format="Float in [0.0, 1.0]",
        limitations="Lightweight lexical vector fallback; not a neural embedding score unless Sentence Transformers are enabled.",
        reference="Vector space similarity model.",
    ),
    "pass_at_1": MetricDefinition(
        key="pass_at_1",
        name="Pass@1",
        category="code",
        unit="ratio",
        higher_is_better=True,
        compatible_tasks=["coding"],
        definition="Probability that a single generated code sample passes unit checks.",
        calculation_method="1 - C(n-c, k) / C(n, k) with k=1",
        input_requirements="Execution pass/fail indicators per coding sample.",
        output_format="Float in [0.0, 1.0]",
        limitations="Must only be computed in isolated sandboxed execution for untrusted code.",
        reference="Chen et al. (2021), HumanEval / Codex.",
    ),
    "latency_ms": MetricDefinition(
        key="latency_ms",
        name="Mean Latency",
        category="efficiency",
        unit="ms",
        higher_is_better=False,
        compatible_tasks=ALL_TASKS,
        definition="Average wall-clock time per evaluated sample in milliseconds.",
        calculation_method="mean(sample_latency_ms)",
        input_requirements="Recorded per-sample durations in ms.",
        output_format="Non-negative float (ms)",
        limitations="Depends heavily on hardware, batch size, and network latency for remote APIs.",
        reference="Systems efficiency benchmarking.",
    ),
    "throughput_sps": MetricDefinition(
        key="throughput_sps",
        name="Throughput",
        category="efficiency",
        unit="samples/s",
        higher_is_better=True,
        compatible_tasks=ALL_TASKS,
        definition="Number of benchmark samples processed per second.",
        calculation_method="total_samples / total_elapsed_seconds",
        input_requirements="Total sample count and elapsed runtime.",
        output_format="Non-negative float (samples/s)",
        limitations="Not comparable across different hardware tiers without metadata.",
        reference="Systems efficiency benchmarking.",
    ),
    "tokens_per_second": MetricDefinition(
        key="tokens_per_second",
        name="Tokens per Second",
        category="efficiency",
        unit="tok/s",
        higher_is_better=True,
        compatible_tasks=ALL_TASKS,
        definition="Estimated or measured output tokens generated per second.",
        calculation_method="total_output_tokens / total_elapsed_seconds",
        input_requirements="Output token count and elapsed runtime.",
        output_format="Non-negative float (tok/s)",
        limitations="Approximated by whitespace tokens when tokenizer count is unavailable.",
        reference="LLM inference efficiency standard.",
    ),
}


def list_metrics() -> list[dict[str, Any]]:
    return [asdict(m) for m in METRIC_REGISTRY.values()]


def get_compatible_metrics(task: str) -> list[dict[str, Any]]:
    return [asdict(m) for m in METRIC_REGISTRY.values() if task in m.compatible_tasks]


def compute_metrics_for_task(
    task: str,
    predictions: list[str],
    references: list[str],
    selected_metrics: list[str] | None = None,
    latencies_ms: list[float] | None = None,
    total_duration_s: float | None = None,
    code_pass_flags: list[bool] | None = None,
) -> dict[str, MetricResult]:
    """Compute validated metrics compatible with the requested task."""
    compatible = {k for k, v in METRIC_REGISTRY.items() if task in v.compatible_tasks}
    if selected_metrics:
        invalid = [m for m in selected_metrics if m not in METRIC_REGISTRY]
        if invalid:
            raise ValueError(f"Unknown metrics requested: {invalid}")
        incompatible = [m for m in selected_metrics if m not in compatible]
        if incompatible:
            raise ValueError(f"Metrics {incompatible} are incompatible with task '{task}'")
        targets = selected_metrics
    else:
        targets = [
            k for k in ["accuracy", "exact_match", "f1", "rouge_l", "pass_at_1", "latency_ms", "throughput_sps", "tokens_per_second"]
            if k in compatible
        ]

    n = len(predictions)
    results: dict[str, MetricResult] = {}

    if any(m in targets for m in ("precision", "recall", "f1")):
        p, r, f1 = compute_token_f1_prf(predictions, references)
        if "precision" in targets:
            results["precision"] = MetricResult("precision", METRIC_REGISTRY["precision"].name, p, "ratio", True, n)
        if "recall" in targets:
            results["recall"] = MetricResult("recall", METRIC_REGISTRY["recall"].name, r, "ratio", True, n)
        if "f1" in targets:
            results["f1"] = MetricResult("f1", METRIC_REGISTRY["f1"].name, f1, "ratio", True, n)

    simple_fns: dict[str, Callable[[list[str], list[str]], float]] = {
        "accuracy": compute_accuracy,
        "exact_match": compute_exact_match,
        "rouge_l": compute_rouge_l,
        "bleu": compute_bleu,
        "semantic_similarity": compute_semantic_similarity,
    }
    for key, fn in simple_fns.items():
        if key in targets:
            val = fn(predictions, references)
            defn = METRIC_REGISTRY[key]
            results[key] = MetricResult(key, defn.name, val, defn.unit, defn.higher_is_better, n)

    if "pass_at_1" in targets and code_pass_flags is not None:
        passed = sum(1 for flag in code_pass_flags if flag)
        val = passed / len(code_pass_flags) if code_pass_flags else 0.0
        defn = METRIC_REGISTRY["pass_at_1"]
        results["pass_at_1"] = MetricResult(
            "pass_at_1", defn.name, round(val, 6), defn.unit, True, len(code_pass_flags),
            details={"passed": passed, "total": len(code_pass_flags)},
        )

    if "latency_ms" in targets and latencies_ms:
        avg_lat = sum(latencies_ms) / len(latencies_ms)
        results["latency_ms"] = MetricResult(
            "latency_ms", METRIC_REGISTRY["latency_ms"].name, round(avg_lat, 3), "ms", False, len(latencies_ms),
            details={"min_ms": round(min(latencies_ms), 3), "max_ms": round(max(latencies_ms), 3)},
        )

    if "throughput_sps" in targets and total_duration_s and total_duration_s > 0:
        sps = n / total_duration_s
        results["throughput_sps"] = MetricResult(
            "throughput_sps", METRIC_REGISTRY["throughput_sps"].name, round(sps, 3), "samples/s", True, n
        )

    if "tokens_per_second" in targets and total_duration_s and total_duration_s > 0:
        total_out_toks = sum(max(1, len(str(p).split())) for p in predictions)
        tps = total_out_toks / total_duration_s
        results["tokens_per_second"] = MetricResult(
            "tokens_per_second", METRIC_REGISTRY["tokens_per_second"].name, round(tps, 3), "tok/s", True, n
        )

    return results
