export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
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
  health: () => request<{ status: string; version: string; hf_inference_enabled: boolean; counts: { models: number; benchmarks: number; evaluations: number } }>("/api/v1/health"),
  listModels: () => request<import("./types").ModelRecord[]>("/api/v1/models"),
  discoverModels: (q: string, task?: string) =>
    request<{ source: string; live: boolean; warning?: string; results: import("./types").ModelRecord[] }>(
      `/api/v1/models/discover?q=${encodeURIComponent(q)}${task ? `&task=${encodeURIComponent(task)}` : ""}&limit=12`
    ),
  importModel: (repo_id: string) =>
    request<import("./types").ModelRecord>("/api/v1/models/import", {
      method: "POST",
      body: JSON.stringify({ repo_id }),
    }),
  toggleFavorite: (repo_id: string) =>
    request<{ repo_id: string; is_favorite: boolean }>(`/api/v1/models/${encodeURIComponent(repo_id)}/favorite`, {
      method: "POST",
    }),
  listBenchmarks: () => request<import("./types").Benchmark[]>("/api/v1/benchmarks"),
  listMetrics: () => request<{ count: number; metrics: Array<{ key: string; name: string; category: string; unit: string; definition: string; limitations: string; compatible_tasks: string[] }> }>("/api/v1/benchmarks/metrics"),
  createBenchmark: (payload: {
    name: string;
    slug: string;
    category: string;
    description: string;
    samples: Array<{ prompt: string; expected_output: string }>;
  }) =>
    request<import("./types").Benchmark>("/api/v1/benchmarks", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listEvaluations: () => request<import("./types").EvaluationRun[]>("/api/v1/evaluations"),
  runEvaluation: (payload: {
    model_repo_id: string;
    benchmark_slug: string;
    sample_limit: number;
    random_seed: number;
    execution_mode: string;
    experiment_name?: string;
  }) =>
    request<import("./types").EvaluationRun>("/api/v1/evaluations", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  verifyPassport: (evalId: string) =>
    request<{ evaluation_id: string; verification: { valid: boolean; note: string; recomputed_sha256?: string } }>(
      `/api/v1/evaluations/${evalId}/passport`
    ),
  compare: (models: string[], benchmark_slug?: string) =>
    request<{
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
    ),
  leaderboard: (benchmark_slug?: string, tier?: string) => {
    const params = new URLSearchParams();
    if (benchmark_slug) params.set("benchmark_slug", benchmark_slug);
    if (tier) params.set("tier", tier);
    const qs = params.toString();
    return request<{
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
  },
  insights: () => request<{ count: number; items: Array<{ evaluation_id: string; experiment_name: string; model_repo_id: string; benchmark_slug: string; execution_mode: string; primary_metric: string; primary_score: number | null; insights: import("./types").EvaluationRun["insights_json"]; bias_report: import("./types").EvaluationRun["bias_report_json"]; created_at: string }> }>("/api/v1/insights"),
  listSubmissions: () => request<import("./types").CommunitySubmission[]>("/api/v1/community/submissions"),
  createSubmission: (payload: { title: string; submission_type: string; author: string; description: string; payload_url?: string }) =>
    request<import("./types").CommunitySubmission>("/api/v1/community/submissions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
