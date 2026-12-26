export interface ModelRecord {
  id: string;
  repo_id: string;
  name: string;
  provider: string;
  architecture: string;
  task: string;
  license: string;
  revision: string;
  parameter_count?: string | null;
  context_window?: number | null;
  languages: string[];
  tags: string[];
  model_card_summary: string;
  source_url: string;
  is_favorite?: boolean;
  downloads?: number | null;
  likes?: number | null;
  source?: string;
}

export interface Benchmark {
  id: string;
  slug: string;
  name: string;
  category: string;
  version: string;
  description: string;
  license: string;
  source_type: string;
  default_metrics: string[];
  sample_count: number;
  is_official: boolean;
}

export interface MetricEntry {
  key: string;
  name: string;
  value: number;
  unit: string;
  higher_is_better: boolean;
  sample_count: number;
}

export interface EvaluationRun {
  id: string;
  experiment_name: string;
  model_repo_id: string;
  model_revision: string;
  benchmark_slug: string;
  benchmark_version: string;
  task: string;
  execution_mode: string;
  result_tier: string;
  status: string;
  sample_count: number;
  random_seed: number;
  metrics_json: Record<string, MetricEntry>;
  primary_score: number | null;
  primary_metric_name: string;
  confidence_interval_json?: { lower: number; upper: number; level: number; method: string } | null;
  bias_report_json: {
    sample_count?: number;
    findings?: Array<{ code: string; severity: string; title: string; explanation: string; recommendation: string }>;
    disclaimer?: string;
  };
  insights_json: {
    strengths?: Array<{ title: string; detail: string; linked_metric: string }>;
    weaknesses?: Array<{ title: string; detail: string; linked_metric: string }>;
    warnings?: Array<{ type: string; message: string; linked_metric: string }>;
    recommended_next_tests?: string[];
  };
  sample_outputs_json: Array<{
    index: number;
    sample_id: string;
    prompt: string;
    expected: string;
    prediction: string;
    exact_match: boolean;
    latency_ms: number;
  }>;
  passport_json: {
    passport_sha256?: string;
    evaluation_date?: string;
    known_limitations?: string[];
  };
  duration_seconds?: number | null;
  created_at: string;
}

export interface CommunitySubmission {
  id: string;
  title: string;
  submission_type: string;
  author: string;
  description: string;
  payload_url?: string | null;
  status: string;
  notes: string;
  created_at: string;
}
