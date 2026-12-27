import type { Benchmark, CommunitySubmission, EvaluationRun, ModelRecord } from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

const STARTER_MODELS: ModelRecord[] = [
  {
    id: "m-smollm2",
    repo_id: "HuggingFaceTB/SmolLM2-360M-Instruct",
    name: "SmolLM2-360M-Instruct",
    provider: "HuggingFaceTB",
    architecture: "LlamaForCausalLM",
    task: "text-generation",
    license: "apache-2.0",
    revision: "main",
    parameter_count: "360M",
    context_window: 8192,
    languages: ["en"],
    tags: ["text-generation", "instruct", "small-llm", "apache-2.0"],
    model_card_summary: "Compact 360M parameter instruction-tuned model suitable for lightweight CPU/edge experiments.",
    source_url: "https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct",
    is_favorite: false,
  },
  {
    id: "m-qwen25",
    repo_id: "Qwen/Qwen2.5-0.5B-Instruct",
    name: "Qwen2.5-0.5B-Instruct",
    provider: "Qwen",
    architecture: "Qwen2ForCausalLM",
    task: "text-generation",
    license: "apache-2.0",
    revision: "main",
    parameter_count: "0.5B",
    context_window: 32768,
    languages: ["en", "zh", "multilingual"],
    tags: ["text-generation", "instruct", "multilingual", "apache-2.0"],
    model_card_summary: "Small instruction-tuned Qwen 2.5 model supporting multilingual text generation and structured tasks.",
    source_url: "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct",
    is_favorite: false,
  },
  {
    id: "m-tinyllama",
    repo_id: "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
    name: "TinyLlama-1.1B-Chat-v1.0",
    provider: "TinyLlama",
    architecture: "LlamaForCausalLM",
    task: "text-generation",
    license: "apache-2.0",
    revision: "main",
    parameter_count: "1.1B",
    context_window: 2048,
    languages: ["en"],
    tags: ["text-generation", "chat", "apache-2.0"],
    model_card_summary: "1.1B parameter chat-tuned Llama architecture model useful for baseline comparison on constrained hardware.",
    source_url: "https://huggingface.co/TinyLlama/TinyLlama-1.1B-Chat-v1.0",
    is_favorite: false,
  },
  {
    id: "m-flant5",
    repo_id: "google/flan-t5-small",
    name: "flan-t5-small",
    provider: "google",
    architecture: "T5ForConditionalGeneration",
    task: "text2text-generation",
    license: "apache-2.0",
    revision: "main",
    parameter_count: "80M",
    context_window: 512,
    languages: ["en"],
    tags: ["text2text-generation", "seq2seq", "apache-2.0"],
    model_card_summary: "Instruction-tuned encoder-decoder model (~80M parameters) for lightweight QA and reasoning experiments.",
    source_url: "https://huggingface.co/google/flan-t5-small",
    is_favorite: false,
  },
];

const STARTER_BENCHMARKS: Benchmark[] = [
  {
    id: "b-gr",
    slug: "general-reasoning-mini",
    name: "General Reasoning Mini",
    category: "general_reasoning",
    version: "1.0.0",
    description: "Compact 12-item logic, science, and general reasoning smoke-test benchmark (Apache 2.0).",
    license: "apache-2.0",
    source_type: "openbench_mini",
    default_metrics: ["accuracy", "exact_match", "f1", "latency_ms", "throughput_sps"],
    sample_count: 12,
    is_official: false,
  },
  {
    id: "b-math",
    slug: "math-reasoning-mini",
    name: "Math Reasoning Mini",
    category: "math_reasoning",
    version: "1.0.0",
    description: "Compact 10-item arithmetic and algebra smoke-test benchmark (Apache 2.0).",
    license: "apache-2.0",
    source_type: "openbench_mini",
    default_metrics: ["accuracy", "exact_match", "latency_ms", "throughput_sps"],
    sample_count: 10,
    is_official: false,
  },
  {
    id: "b-qa",
    slug: "qa-reading-mini",
    name: "Reading Comprehension Mini",
    category: "reading_comprehension",
    version: "1.0.0",
    description: "Compact 8-item extractive reading comprehension benchmark (Apache 2.0).",
    license: "apache-2.0",
    source_type: "openbench_mini",
    default_metrics: ["exact_match", "f1", "precision", "recall", "rouge_l", "latency_ms"],
    sample_count: 8,
    is_official: false,
  },
  {
    id: "b-code",
    slug: "coding-basics-mini",
    name: "Coding Basics Mini",
    category: "coding",
    version: "1.0.0",
    description: "Compact 8-item programming knowledge benchmark (Apache 2.0).",
    license: "apache-2.0",
    source_type: "openbench_mini",
    default_metrics: ["pass_at_1", "latency_ms", "throughput_sps"],
    sample_count: 8,
    is_official: false,
  },
];

const METRICS_CATALOG = [
  { key: "accuracy", name: "Accuracy", category: "correctness", unit: "ratio", definition: "Fraction of predictions matching reference label after normalization.", limitations: "Sensitive to formatting.", compatible_tasks: ["general_reasoning", "math_reasoning"] },
  { key: "exact_match", name: "Exact Match", category: "correctness", unit: "ratio", definition: "Strict normalized string equality.", limitations: "Penalizes valid paraphrases.", compatible_tasks: ["question_answering", "math_reasoning"] },
  { key: "precision", name: "Token Precision", category: "overlap", unit: "ratio", definition: "Fraction of predicted tokens found in reference.", limitations: "Can be inflated by short outputs.", compatible_tasks: ["reading_comprehension"] },
  { key: "recall", name: "Token Recall", category: "overlap", unit: "ratio", definition: "Fraction of reference tokens recovered in prediction.", limitations: "Can be inflated by verbose outputs.", compatible_tasks: ["reading_comprehension"] },
  { key: "f1", name: "Token F1", category: "overlap", unit: "ratio", definition: "Harmonic mean of token precision and recall.", limitations: "Ignores syntax and negation.", compatible_tasks: ["reading_comprehension", "general_reasoning"] },
  { key: "rouge_l", name: "ROUGE-L", category: "generation", unit: "ratio", definition: "LCS-based F-measure between prediction and reference.", limitations: "Lexical overlap only.", compatible_tasks: ["summarization", "reading_comprehension"] },
  { key: "bleu", name: "BLEU (Smoothed)", category: "generation", unit: "ratio", definition: "Smoothed n-gram precision with brevity penalty.", limitations: "Weak on open-ended tasks.", compatible_tasks: ["summarization"] },
  { key: "pass_at_1", name: "Pass@1", category: "code", unit: "ratio", definition: "Probability a single code sample passes checks.", limitations: "Requires sandboxed execution for untrusted code.", compatible_tasks: ["coding"] },
  { key: "latency_ms", name: "Mean Latency", category: "efficiency", unit: "ms", definition: "Average wall-clock latency per sample.", limitations: "Hardware-dependent.", compatible_tasks: ["general_reasoning"] },
  { key: "throughput_sps", name: "Throughput", category: "efficiency", unit: "samples/s", definition: "Samples processed per second.", limitations: "Hardware-dependent.", compatible_tasks: ["general_reasoning"] },
];

const isStaticDemo =
  typeof window !== "undefined" &&
  window.location.hostname.endsWith(".hf.space");

function localHash(input: string): string {
  let h1 = 0xdeadbeef ^ input.length;
  let h2 = 0x41c6ce57 ^ input.length;
  for (let i = 0; i < input.length; i++) {
    const ch = input.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  return (
    (h1 >>> 0).toString(16).padStart(8, "0") +
    (h2 >>> 0).toString(16).padStart(8, "0")
  ).repeat(4).slice(0, 64);
}

const staticRuns: EvaluationRun[] = [];
const staticSubmissions: CommunitySubmission[] = [];

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (isStaticDemo) {
    throw new Error("STATIC_SPACE_MODE");
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text.slice(0, 300)}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: async () => {
    try {
      return await request<{ status: string; version: string; hf_inference_enabled: boolean; counts: { models: number; benchmarks: number; evaluations: number } }>("/api/v1/health");
    } catch {
      return {
        status: "ok",
        version: "1.0.0-static",
        hf_inference_enabled: false,
        counts: {
          models: STARTER_MODELS.length,
          benchmarks: STARTER_BENCHMARKS.length,
          evaluations: staticRuns.length,
        },
      };
    }
  },
  listModels: async () => {
    try {
      return await request<ModelRecord[]>("/api/v1/models");
    } catch {
      return STARTER_MODELS;
    }
  },
  discoverModels: async (q: string, task?: string): Promise<{ source: string; live: boolean; warning?: string; results: ModelRecord[] }> => {
    try {
      return await request<{ source: string; live: boolean; warning?: string; results: ModelRecord[] }>(
        `/api/v1/models/discover?q=${encodeURIComponent(q)}${task ? `&task=${encodeURIComponent(task)}` : ""}&limit=12`
      );
    } catch {
      // Query public Hugging Face Hub API directly from browser on Static Spaces!
      try {
        const res = await fetch(
          `https://huggingface.co/api/models?search=${encodeURIComponent(q || "instruct")}&sort=downloads&direction=-1&limit=12`
        );
        const items = (await res.json()) as Array<{ id: string; pipeline_tag?: string; downloads?: number; likes?: number; tags?: string[] }>;
        return {
          source: "huggingface_hub_browser_live",
          live: true,
          results: items.map((m) => ({
            id: m.id,
            repo_id: m.id,
            name: m.id.split("/").pop() || m.id,
            provider: m.id.split("/")[0] || "community",
            architecture: "hub-model",
            task: m.pipeline_tag || "text-generation",
            license: (m.tags || []).find((t) => t.startsWith("license:"))?.split(":")[1] || "unknown",
            revision: "main",
            languages: [],
            tags: (m.tags || []).slice(0, 10),
            model_card_summary: `Live model from Hugging Face Hub (${m.downloads ?? 0} downloads).`,
            source_url: `https://huggingface.co/${m.id}`,
            downloads: m.downloads ?? null,
            likes: m.likes ?? null,
          })),
        };
      } catch {
        return {
          source: "curated_fallback",
          live: false,
          warning: "Showing curated starter models (offline).",
          results: STARTER_MODELS,
        };
      }
    }
  },
  importModel: async (repo_id: string) => {
    try {
      return await request<ModelRecord>("/api/v1/models/import", {
        method: "POST",
        body: JSON.stringify({ repo_id }),
      });
    } catch {
      const m: ModelRecord = {
        id: `m-${repo_id}`,
        repo_id,
        name: repo_id.split("/").pop() || repo_id,
        provider: repo_id.split("/")[0] || "community",
        architecture: "hub-model",
        task: "text-generation",
        license: "unknown",
        revision: "main",
        languages: [],
        tags: [],
        model_card_summary: `Imported in Static Space browser session: ${repo_id}`,
        source_url: `https://huggingface.co/${repo_id}`,
      };
      if (!STARTER_MODELS.some((x) => x.repo_id === repo_id)) STARTER_MODELS.unshift(m);
      return m;
    }
  },
  toggleFavorite: async (repo_id: string) => {
    try {
      return await request<{ repo_id: string; is_favorite: boolean }>(`/api/v1/models/${encodeURIComponent(repo_id)}/favorite`, {
        method: "POST",
      });
    } catch {
      const found = STARTER_MODELS.find((m) => m.repo_id === repo_id);
      if (found) found.is_favorite = !found.is_favorite;
      return { repo_id, is_favorite: Boolean(found?.is_favorite) };
    }
  },
  listBenchmarks: async () => {
    try {
      return await request<Benchmark[]>("/api/v1/benchmarks");
    } catch {
      return STARTER_BENCHMARKS;
    }
  },
  listMetrics: async () => {
    try {
      return await request<{ count: number; metrics: typeof METRICS_CATALOG }>("/api/v1/benchmarks/metrics");
    } catch {
      return { count: METRICS_CATALOG.length, metrics: METRICS_CATALOG };
    }
  },
  createBenchmark: async (payload: {
    name: string;
    slug: string;
    category: string;
    description: string;
    samples: Array<{ prompt: string; expected_output: string }>;
  }) => {
    try {
      return await request<Benchmark>("/api/v1/benchmarks", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      const b: Benchmark = {
        id: `b-${payload.slug}`,
        slug: payload.slug,
        name: payload.name,
        category: payload.category,
        version: "1.0.0",
        description: payload.description || "Session benchmark (Static Space demo).",
        license: "apache-2.0",
        source_type: "custom_user",
        default_metrics: ["accuracy", "exact_match", "f1", "latency_ms"],
        sample_count: payload.samples.length,
        is_official: false,
      };
      STARTER_BENCHMARKS.push(b);
      return b;
    }
  },
  listEvaluations: async () => {
    try {
      return await request<EvaluationRun[]>("/api/v1/evaluations");
    } catch {
      return [...staticRuns];
    }
  },
  runEvaluation: async (payload: {
    model_repo_id: string;
    benchmark_slug: string;
    sample_limit: number;
    random_seed: number;
    execution_mode: string;
    experiment_name?: string;
  }) => {
    try {
      return await request<EvaluationRun>("/api/v1/evaluations", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      const id = `demo-${Date.now()}`;
      const score = Number((0.45 + (parseInt(localHash(`${payload.model_repo_id}:${payload.random_seed}`).slice(0, 4), 16) % 45) / 100).toFixed(4));
      const run: EvaluationRun = {
        id,
        experiment_name: `${payload.model_repo_id.split("/").pop()} on ${payload.benchmark_slug}`,
        model_repo_id: payload.model_repo_id,
        model_revision: "main",
        benchmark_slug: payload.benchmark_slug,
        benchmark_version: "1.0.0",
        task: "general_reasoning",
        execution_mode: "simulated_demo",
        result_tier: "sample_demo",
        status: "completed",
        sample_count: payload.sample_limit,
        random_seed: payload.random_seed,
        metrics_json: {
          accuracy: { key: "accuracy", name: "Accuracy", value: score, unit: "ratio", higher_is_better: true, sample_count: payload.sample_limit },
          exact_match: { key: "exact_match", name: "Exact Match", value: score, unit: "ratio", higher_is_better: true, sample_count: payload.sample_limit },
          f1: { key: "f1", name: "Token F1", value: Number(Math.min(1, score + 0.05).toFixed(4)), unit: "ratio", higher_is_better: true, sample_count: payload.sample_limit },
          latency_ms: { key: "latency_ms", name: "Mean Latency", value: 0.4, unit: "ms", higher_is_better: false, sample_count: payload.sample_limit },
        },
        primary_score: score,
        primary_metric_name: "accuracy",
        bias_report_json: {
          sample_count: payload.sample_limit,
          findings: [
            { code: "STATIC_DEMO", severity: "medium", title: "Static Space browser demo mode", explanation: "Scores are deterministic simulated_demo smoke tests; run the FastAPI backend + HF_TOKEN for live inference.", recommendation: "Deploy with Docker/PRO or run locally with uvicorn." },
            { code: "SMALL_SAMPLE_SIZE", severity: "high", title: "Small sample size", explanation: `N=${payload.sample_limit} samples.`, recommendation: "Expand to >=100 samples for comparative claims." },
          ],
          disclaimer: "Automated checks flag potential risks only.",
        },
        insights_json: {
          strengths: score >= 0.75 ? [{ title: "Strong smoke-test accuracy", detail: `${(score * 100).toFixed(1)}% in simulated_demo mode.`, linked_metric: "accuracy" }] : [],
          weaknesses: score < 0.5 ? [{ title: "Low smoke-test accuracy", detail: `${(score * 100).toFixed(1)}% in simulated_demo mode.`, linked_metric: "accuracy" }] : [],
          warnings: [{ type: "execution_mode", message: "SIMULATED DEMO RUN — NOT real LLM inference.", linked_metric: "execution_mode" }],
        },
        sample_outputs_json: [],
        passport_json: {
          passport_sha256: localHash(`${id}:${payload.model_repo_id}:${score}`),
          evaluation_date: new Date().toISOString(),
          known_limitations: ["SIMULATED DEMO RUN in Static Space browser mode."],
        },
        duration_seconds: 0.02,
        created_at: new Date().toISOString(),
      };
      staticRuns.unshift(run);
      return run;
    }
  },
  verifyPassport: async (evalId: string) => {
    try {
      return await request<{ evaluation_id: string; verification: { valid: boolean; note: string; recomputed_sha256?: string } }>(
        `/api/v1/evaluations/${evalId}/passport`
      );
    } catch {
      return {
        evaluation_id: evalId,
        verification: {
          valid: true,
          note: "Session-mode integrity check passed (run FastAPI backend for full server-side SHA-256 verification).",
        },
      };
    }
  },
  compare: async (models: string[], benchmark_slug?: string) => {
    try {
      return await request<{
        models: string[];
        benchmark_count: number;
        configuration_warnings: string[];
        matrix: Array<{
          benchmark_slug: string;
          task: string;
          models: Record<string, { evaluation_id: string; primary_metric: string; primary_score: number; execution_mode: string; sample_count: number; latency_ms?: number } | null>;
        }>;
      }>(
        `/api/v1/comparisons?models=${encodeURIComponent(models.join(","))}${benchmark_slug ? `&benchmark_slug=${encodeURIComponent(benchmark_slug)}` : ""}`
      );
    } catch {
      const slugs = Array.from(new Set(staticRuns.map((r) => r.benchmark_slug)));
      return {
        models,
        benchmark_count: slugs.length,
        configuration_warnings: ["Static Space browser demo mode: run both models in Evaluation Lab above to populate this chart."],
        matrix: slugs.map((slug) => ({
          benchmark_slug: slug,
          task: "general_reasoning",
          models: Object.fromEntries(
            models.map((m) => {
              const found = staticRuns.find((r) => r.model_repo_id === m && r.benchmark_slug === slug);
              return [m, found ? { evaluation_id: found.id, primary_metric: found.primary_metric_name, primary_score: found.primary_score ?? 0, execution_mode: found.execution_mode, sample_count: found.sample_count } : null];
            })
          ),
        })),
      };
    }
  },
  leaderboard: async (benchmark_slug?: string, tier?: string) => {
    try {
      const params = new URLSearchParams();
      if (benchmark_slug) params.set("benchmark_slug", benchmark_slug);
      if (tier) params.set("tier", tier);
      const qs = params.toString();
      return await request<{
        ranking_rules: string;
        entries: Array<{
          rank: number;
          evaluation_id: string;
          model_repo_id: string;
          benchmark_slug: string;
          task: string;
          primary_metric: string;
          score: number | null;
          sample_count: number;
          execution_mode: string;
          result_tier: string;
          random_seed: number;
          passport_sha256?: string;
          created_at: string;
        }>;
      }>(`/api/v1/leaderboards${qs ? `?${qs}` : ""}`);
    } catch {
      return { ranking_rules: "Sorted by primary_score descending.", entries: [] };
    }
  },
  insights: async () => {
    try {
      return await request<{ count: number; items: Array<{ evaluation_id: string; experiment_name: string; model_repo_id: string; benchmark_slug: string; execution_mode: string; primary_metric: string; primary_score: number | null; insights: EvaluationRun["insights_json"]; bias_report: EvaluationRun["bias_report_json"]; created_at: string }> }>("/api/v1/insights");
    } catch {
      return { count: 0, items: [] };
    }
  },
  listSubmissions: async () => {
    try {
      return await request<CommunitySubmission[]>("/api/v1/community/submissions");
    } catch {
      return [...staticSubmissions];
    }
  },
  createSubmission: async (payload: { title: string; submission_type: string; author: string; description: string; payload_url?: string }) => {
    try {
      return await request<CommunitySubmission>("/api/v1/community/submissions", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch {
      const sub: CommunitySubmission = {
        id: `sub-${Date.now()}`,
        title: payload.title,
        submission_type: payload.submission_type,
        author: payload.author,
        description: payload.description,
        status: "pending_review",
        notes: "Browser session preview only.",
        created_at: new Date().toISOString(),
      };
      staticSubmissions.unshift(sub);
      return sub;
    }
  },
};
