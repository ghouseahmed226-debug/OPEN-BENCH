"use client";

import React, { useEffect, useMemo, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  CheckCircle2,
  Cpu,
  Download,
  ExternalLink,
  FlaskConical,
  GitCompare,
  Layers,
  Moon,
  Plus,
  Search,
  ShieldCheck,
  Sparkles,
  Star,
  Sun,
  Trophy,
  Users,
  AlertTriangle,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { API_BASE, api } from "@/lib/api";
import type { Benchmark, CommunitySubmission, EvaluationRun, ModelRecord } from "@/lib/types";

type NavKey =
  | "overview"
  | "models"
  | "benchmarks"
  | "lab"
  | "compare"
  | "leaderboards"
  | "experiments"
  | "insights"
  | "community"
  | "docs";

const NAV_ITEMS: Array<{ key: NavKey; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { key: "overview", label: "Overview", icon: Activity },
  { key: "models", label: "Explore Models", icon: Search },
  { key: "benchmarks", label: "Benchmarks", icon: Layers },
  { key: "lab", label: "Evaluation Lab", icon: FlaskConical },
  { key: "compare", label: "Compare Models", icon: GitCompare },
  { key: "leaderboards", label: "Leaderboards", icon: Trophy },
  { key: "experiments", label: "Experiments", icon: BarChart3 },
  { key: "insights", label: "Research Insights", icon: Sparkles },
  { key: "community", label: "Community", icon: Users },
  { key: "docs", label: "Documentation", icon: BookOpen },
];

export default function OpenBenchApp() {
  const [nav, setNav] = useState<NavKey>("overview");
  const [light, setLight] = useState(false);
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");
  const [counts, setCounts] = useState({ models: 0, benchmarks: 0, evaluations: 0 });
  const [hfInfEnabled, setHfInfEnabled] = useState(false);

  const [models, setModels] = useState<ModelRecord[]>([]);
  const [benchmarks, setBenchmarks] = useState<Benchmark[]>([]);
  const [evaluations, setEvaluations] = useState<EvaluationRun[]>([]);
  const [submissions, setSubmissions] = useState<CommunitySubmission[]>([]);
  const [metricsCatalog, setMetricsCatalog] = useState<Array<{ key: string; name: string; category: string; unit: string; definition: string; limitations: string }>>([]);

  // Discovery state
  const [searchQ, setSearchQ] = useState("instruct");
  const [discoverResults, setDiscoverResults] = useState<ModelRecord[]>([]);
  const [discoverSource, setDiscoverSource] = useState("");
  const [discoverWarning, setDiscoverWarning] = useState("");
  const [searching, setSearching] = useState(false);

  // Evaluation lab state
  const [evalModel, setEvalModel] = useState("HuggingFaceTB/SmolLM2-360M-Instruct");
  const [evalBench, setEvalBench] = useState("general-reasoning-mini");
  const [evalSamples, setEvalSamples] = useState(12);
  const [evalSeed, setEvalSeed] = useState(42);
  const [evalMode, setEvalMode] = useState("simulated_demo");
  const [runningEval, setRunningEval] = useState(false);
  const [latestRun, setLatestRun] = useState<EvaluationRun | null>(null);
  const [passportVerifyMsg, setPassportVerifyMsg] = useState<string>("");

  // Compare state
  const [cmpModelA, setCmpModelA] = useState("HuggingFaceTB/SmolLM2-360M-Instruct");
  const [cmpModelB, setCmpModelB] = useState("Qwen/Qwen2.5-0.5B-Instruct");
  const [cmpData, setCmpData] = useState<{
    configuration_warnings: string[];
    matrix: Array<{
      benchmark_slug: string;
      task: string;
      models: Record<string, { primary_metric: string; primary_score: number; execution_mode: string; sample_count: number; latency_ms?: number } | null>;
    }>;
  } | null>(null);

  // Custom benchmark form
  const [bmName, setBmName] = useState("");
  const [bmSlug, setBmSlug] = useState("");
  const [bmCat, setBmCat] = useState("general_reasoning");
  const [bmDesc, setBmDesc] = useState("");
  const [bmJsonl, setBmJsonl] = useState(
    '{"prompt":"What is the capital of India?","expected_output":"New Delhi"}\n{"prompt":"What is 9 * 7?","expected_output":"63"}'
  );
  const [bmFeedback, setBmFeedback] = useState("");

  // Community form
  const [subTitle, setSubTitle] = useState("");
  const [subType, setSubType] = useState("benchmark");
  const [subAuthor, setSubAuthor] = useState("ghouseahmed");
  const [subDesc, setSubDesc] = useState("");
  const [subFeedback, setSubFeedback] = useState("");

  const [toast, setToast] = useState<string>("");

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(""), 4000);
  };

  async function refreshAll() {
    try {
      const h = await api.health();
      setApiStatus("online");
      setCounts(h.counts);
      setHfInfEnabled(h.hf_inference_enabled);
      const [m, b, e, s, mc] = await Promise.all([
        api.listModels(),
        api.listBenchmarks(),
        api.listEvaluations(),
        api.listSubmissions(),
        api.listMetrics(),
      ]);
      setModels(m);
      setBenchmarks(b);
      setEvaluations(e);
      setSubmissions(s);
      setMetricsCatalog(mc.metrics);
      if (m.length > 0 && !evalModel) setEvalModel(m[0].repo_id);
      if (b.length > 0 && !evalBench) setEvalBench(b[0].slug);
    } catch {
      setApiStatus("offline");
    }
  }

  useEffect(() => {
    refreshAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("light", light);
  }, [light]);

  async function handleDiscover() {
    setSearching(true);
    setDiscoverWarning("");
    try {
      const res = await api.discoverModels(searchQ);
      setDiscoverResults(res.results);
      setDiscoverSource(res.source);
      if (res.warning) setDiscoverWarning(res.warning);
    } catch (err) {
      setDiscoverWarning(String(err));
    } finally {
      setSearching(false);
    }
  }

  async function handleImport(repoId: string) {
    try {
      await api.importModel(repoId);
      await refreshAll();
      showToast(`Imported ${repoId} into registry.`);
    } catch (err) {
      showToast(`Import failed: ${String(err)}`);
    }
  }

  async function handleFavorite(repoId: string) {
    await api.toggleFavorite(repoId);
    await refreshAll();
  }

  async function handleRunEval(e: React.FormEvent) {
    e.preventDefault();
    setRunningEval(true);
    setPassportVerifyMsg("");
    try {
      const run = await api.runEvaluation({
        model_repo_id: evalModel,
        benchmark_slug: evalBench,
        sample_limit: evalSamples,
        random_seed: evalSeed,
        execution_mode: evalMode,
      });
      setLatestRun(run);
      await refreshAll();
      showToast(`Evaluation completed (${run.primary_metric_name}=${run.primary_score ?? "n/a"}).`);
    } catch (err) {
      showToast(`Evaluation error: ${String(err)}`);
    } finally {
      setRunningEval(false);
    }
  }

  async function handleVerifyPassport(evalId: string) {
    const res = await api.verifyPassport(evalId);
    setPassportVerifyMsg(
      res.verification.valid
        ? `VALID SHA-256 — ${res.verification.note}`
        : `INVALID — ${res.verification.note}`
    );
  }

  async function handleCompare() {
    try {
      const res = await api.compare([cmpModelA, cmpModelB]);
      setCmpData(res);
    } catch (err) {
      showToast(`Compare failed: ${String(err)}`);
    }
  }

  async function handleCreateBenchmark(e: React.FormEvent) {
    e.preventDefault();
    setBmFeedback("");
    try {
      const lines = bmJsonl
        .split("\n")
        .map((l) => l.trim())
        .filter(Boolean)
        .map((l) => JSON.parse(l) as { prompt: string; expected_output: string });
      await api.createBenchmark({
        name: bmName,
        slug: bmSlug,
        category: bmCat,
        description: bmDesc,
        samples: lines,
      });
      setBmFeedback("Benchmark created and validated successfully.");
      setBmName("");
      setBmSlug("");
      setBmDesc("");
      await refreshAll();
    } catch (err) {
      setBmFeedback(`Error: ${String(err)}`);
    }
  }

  async function handleCreateSubmission(e: React.FormEvent) {
    e.preventDefault();
    setSubFeedback("");
    try {
      await api.createSubmission({
        title: subTitle,
        submission_type: subType,
        author: subAuthor,
        description: subDesc,
      });
      setSubFeedback("Submission queued for community review.");
      setSubTitle("");
      setSubDesc("");
      await refreshAll();
    } catch (err) {
      setSubFeedback(`Error: ${String(err)}`);
    }
  }

  const compareChartData = useMemo(() => {
    if (!cmpData) return [];
    return cmpData.matrix.map((row) => ({
      benchmark: row.benchmark_slug,
      [cmpModelA.split("/").pop() || cmpModelA]: row.models[cmpModelA]?.primary_score ?? 0,
      [cmpModelB.split("/").pop() || cmpModelB]: row.models[cmpModelB]?.primary_score ?? 0,
    }));
  }, [cmpData, cmpModelA, cmpModelB]);

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      {/* Sidebar */}
      <aside className="lg:w-64 shrink-0 border-b lg:border-b-0 lg:border-r border-[var(--border)] bg-[var(--surface)] p-4 flex flex-col gap-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center text-white font-bold shadow">
              OB
            </div>
            <div>
              <h1 className="font-bold text-base leading-tight">OpenBench AI</h1>
              <p className="text-[11px] text-[var(--muted)]">v1.0 • Research Suite</p>
            </div>
          </div>
          <button
            onClick={() => setLight((v) => !v)}
            className="p-2 rounded-lg border border-[var(--border)] hover:bg-[var(--surface-elevated)]"
            title="Toggle theme"
          >
            {light ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
          </button>
        </div>

        <nav className="flex lg:flex-col gap-1 overflow-x-auto pb-1 lg:pb-0">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = nav === item.key;
            return (
              <button
                key={item.key}
                onClick={() => setNav(item.key)}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm whitespace-nowrap transition ${
                  active
                    ? "bg-gradient-to-r from-blue-600/20 to-violet-600/20 text-blue-400 border border-blue-500/40 font-medium"
                    : "text-[var(--muted)] hover:bg-[var(--surface-elevated)] hover:text-[var(--text)]"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="mt-auto hidden lg:block glass-card p-3 text-xs space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="text-[var(--muted)]">API Status</span>
            <span
              className={`font-medium ${
                apiStatus === "online" ? "text-emerald-400" : apiStatus === "offline" ? "text-rose-400" : "text-amber-400"
              }`}
            >
              {apiStatus.toUpperCase()}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-[var(--muted)]">HF Inference</span>
            <span className="text-[var(--text)]">{hfInfEnabled ? "Enabled" : "Demo Mode"}</span>
          </div>
          <div className="pt-2 border-t border-[var(--border)] flex gap-2 text-[11px]">
            <a href="https://github.com/ghouseahmed226-debug/OPEN-BENCH" target="_blank" rel="noreferrer" className="text-blue-400 hover:underline flex items-center gap-1">
              GitHub <ExternalLink className="w-3 h-3" />
            </a>
            <a href="https://huggingface.co/ghouseahmed" target="_blank" rel="noreferrer" className="text-violet-400 hover:underline flex items-center gap-1">
              HF Hub <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 p-5 lg:p-8 max-w-7xl mx-auto w-full space-y-6">
        {toast && (
          <div className="fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-xl bg-blue-600 text-white text-sm shadow-xl">
            {toast}
          </div>
        )}

        {apiStatus === "offline" && (
          <div className="glass-card border-amber-500/40 p-4 text-sm flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-amber-300">Backend API unreachable at {API_BASE}</p>
              <p className="text-[var(--muted)]">
                Start the FastAPI backend with <code className="px-1.5 py-0.5 rounded bg-black/30">uvicorn apps.api.app.main:app --port 8000</code>.
              </p>
            </div>
          </div>
        )}

        {/* OVERVIEW / LANDING */}
        {nav === "overview" && (
          <div className="space-y-8">
            <section className="glass-card p-7 lg:p-10 relative overflow-hidden">
              <div className="absolute -top-24 -right-24 w-72 h-72 rounded-full bg-blue-600/15 blur-3xl pointer-events-none" />
              <div className="absolute -bottom-24 left-10 w-72 h-72 rounded-full bg-violet-600/15 blur-3xl pointer-events-none" />
              <div className="relative space-y-5 max-w-3xl">
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-blue-500/10 text-blue-400 border border-blue-500/30">
                  <ShieldCheck className="w-3.5 h-3.5" /> Open-Source LLM Evaluation & Reproducibility
                </span>
                <h2 className="text-3xl lg:text-5xl font-bold tracking-tight">
                  Measure Intelligence. <span className="gradient-text">Compare Models.</span> Advance Open AI.
                </h2>
                <p className="text-[var(--muted)] text-base lg:text-lg leading-relaxed">
                  OpenBench AI unifies Hugging Face model discovery, reproducible mini-benchmarks, task-validated
                  metrics, bias detection, SHA-256 Reproducibility Passports, and transparent comparisons — designed to
                  run cleanly with or without a paid GPU.
                </p>
                <div className="flex flex-wrap gap-3 pt-2">
                  <button
                    onClick={() => setNav("lab")}
                    className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 text-white font-medium hover:opacity-95 transition"
                  >
                    Start Evaluating
                  </button>
                  <button
                    onClick={() => setNav("benchmarks")}
                    className="px-5 py-2.5 rounded-xl border border-[var(--border)] bg-[var(--surface-elevated)] font-medium hover:border-blue-500/50 transition"
                  >
                    Explore Benchmarks
                  </button>
                  <button
                    onClick={() => setNav("compare")}
                    className="px-5 py-2.5 rounded-xl border border-[var(--border)] bg-[var(--surface-elevated)] font-medium hover:border-violet-500/50 transition"
                  >
                    Compare Models
                  </button>
                </div>
              </div>
            </section>

            <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              {[
                { label: "Registered Models", value: counts.models, icon: Cpu },
                { label: "Benchmarks", value: counts.benchmarks, icon: Layers },
                { label: "Saved Evaluations", value: counts.evaluations, icon: FlaskConical },
                { label: "Validated Metrics", value: metricsCatalog.length || 12, icon: ShieldCheck },
              ].map((stat) => {
                const Icon = stat.icon;
                return (
                  <div key={stat.label} className="glass-card p-5 space-y-2">
                    <div className="flex items-center justify-between text-[var(--muted)] text-xs">
                      <span>{stat.label}</span>
                      <Icon className="w-4 h-4 text-blue-400" />
                    </div>
                    <p className="text-3xl font-bold">{stat.value}</p>
                  </div>
                );
              })}
            </section>

            <section className="grid md:grid-cols-3 gap-4">
              <div className="glass-card p-5 space-y-2">
                <ShieldCheck className="w-5 h-5 text-blue-400" />
                <h3 className="font-semibold">Reproducibility Passport</h3>
                <p className="text-sm text-[var(--muted)]">
                  Every run stores model revision, dataset version, random seed, metrics, and a SHA-256 integrity digest.
                </p>
              </div>
              <div className="glass-card p-5 space-y-2">
                <AlertTriangle className="w-5 h-5 text-amber-400" />
                <h3 className="font-semibold">Bias & Quality Detector</h3>
                <p className="text-sm text-[var(--muted)]">
                  Flags small sample sizes, duplicates, missing labels, class imbalance, and misleading metric selections.
                </p>
              </div>
              <div className="glass-card p-5 space-y-2">
                <GitCompare className="w-5 h-5 text-violet-400" />
                <h3 className="font-semibold">Honest Tier Separation</h3>
                <p className="text-sm text-[var(--muted)]">
                  Simulated demo smoke tests are explicitly labelled and separated from live inference and official runs.
                </p>
              </div>
            </section>
          </div>
        )}

        {/* EXPLORE MODELS */}
        {nav === "models" && (
          <div className="space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h2 className="text-2xl font-bold">Explore Models</h2>
                <p className="text-sm text-[var(--muted)]">Search Hugging Face Hub live and import metadata into your registry.</p>
              </div>
              <div className="flex gap-2">
                <input
                  value={searchQ}
                  onChange={(e) => setSearchQ(e.target.value)}
                  placeholder="Search models (e.g. qwen, llama, gemma)..."
                  className="px-3.5 py-2 rounded-xl bg-[var(--surface)] border border-[var(--border)] text-sm w-64"
                />
                <button
                  onClick={handleDiscover}
                  disabled={searching}
                  className="px-4 py-2 rounded-xl bg-blue-600 text-white text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
                >
                  {searching ? "Searching..." : "Discover"}
                </button>
              </div>
            </div>

            {discoverWarning && (
              <div className="glass-card p-3 text-xs text-amber-300 border-amber-500/40">{discoverWarning}</div>
            )}

            {discoverResults.length > 0 && (
              <div className="space-y-3">
                <h3 className="font-semibold text-sm text-[var(--muted)]">
                  Discovery Results ({discoverSource})
                </h3>
                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {discoverResults.map((m) => (
                    <div key={m.repo_id} className="glass-card p-4 space-y-2.5 flex flex-col">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <p className="font-semibold text-sm truncate">{m.repo_id}</p>
                          <p className="text-xs text-[var(--muted)]">{m.task} • {m.license}</p>
                        </div>
                        {m.parameter_count && (
                          <span className="text-[11px] px-2 py-0.5 rounded-full bg-blue-500/15 text-blue-300 shrink-0">
                            {m.parameter_count}
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-[var(--muted)] line-clamp-2 flex-1">{m.model_card_summary}</p>
                      <div className="flex items-center justify-between pt-2 border-t border-[var(--border)]">
                        <a href={m.source_url} target="_blank" rel="noreferrer" className="text-xs text-blue-400 hover:underline flex items-center gap-1">
                          HF Card <ExternalLink className="w-3 h-3" />
                        </a>
                        <button
                          onClick={() => handleImport(m.repo_id)}
                          className="text-xs px-3 py-1 rounded-lg bg-violet-600/20 text-violet-300 border border-violet-500/30 hover:bg-violet-600/30"
                        >
                          + Import
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="space-y-3">
              <h3 className="font-semibold text-sm text-[var(--muted)]">Local Model Registry ({models.length})</h3>
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                {models.map((m) => (
                  <div key={m.id} className="glass-card p-4 space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-semibold text-sm truncate">{m.repo_id}</p>
                        <p className="text-xs text-[var(--muted)]">{m.architecture} • {m.license}</p>
                      </div>
                      <button onClick={() => handleFavorite(m.repo_id)} title="Toggle favorite">
                        <Star className={`w-4 h-4 ${m.is_favorite ? "fill-amber-400 text-amber-400" : "text-[var(--muted)]"}`} />
                      </button>
                    </div>
                    <p className="text-xs text-[var(--muted)] line-clamp-2">{m.model_card_summary}</p>
                    <div className="flex items-center justify-between pt-2">
                      <span className="text-[11px] text-[var(--muted)]">{m.parameter_count || "size unverified"}</span>
                      <button
                        onClick={() => {
                          setEvalModel(m.repo_id);
                          setNav("lab");
                        }}
                        className="text-xs px-3 py-1 rounded-lg bg-blue-600 text-white hover:bg-blue-500"
                      >
                        Evaluate
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* BENCHMARKS */}
        {nav === "benchmarks" && (
          <div className="space-y-6">
            <div>
              <h2 className="text-2xl font-bold">Benchmarks & Custom Builder</h2>
              <p className="text-sm text-[var(--muted)]">Built-in Apache-2.0 mini benchmarks plus schema-validated custom benchmark creation.</p>
            </div>
            <div className="grid md:grid-cols-2 gap-4">
              {benchmarks.map((b) => (
                <div key={b.id} className="glass-card p-5 space-y-2.5">
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold">{b.name}</h3>
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-violet-500/15 text-violet-300">
                      {b.sample_count} samples • v{b.version}
                    </span>
                  </div>
                  <p className="text-xs text-[var(--muted)]">{b.description}</p>
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {b.default_metrics.map((mk) => (
                      <span key={mk} className="text-[10px] px-2 py-0.5 rounded bg-[var(--surface-elevated)] border border-[var(--border)]">
                        {mk}
                      </span>
                    ))}
                  </div>
                  <div className="pt-2 flex justify-end">
                    <button
                      onClick={() => {
                        setEvalBench(b.slug);
                        setNav("lab");
                      }}
                      className="text-xs px-3 py-1.5 rounded-lg bg-blue-600 text-white hover:bg-blue-500"
                    >
                      Run in Evaluation Lab
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <form onSubmit={handleCreateBenchmark} className="glass-card p-6 space-y-4">
              <div className="flex items-center gap-2 font-semibold">
                <Plus className="w-4 h-4 text-blue-400" /> Create Custom Benchmark (JSONL)
              </div>
              <div className="grid md:grid-cols-3 gap-3">
                <input
                  required
                  value={bmName}
                  onChange={(e) => setBmName(e.target.value)}
                  placeholder="Benchmark name"
                  className="px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm"
                />
                <input
                  required
                  value={bmSlug}
                  onChange={(e) => setBmSlug(e.target.value.toLowerCase().replace(/[^a-z0-9-_]/g, "-"))}
                  placeholder="slug-name"
                  className="px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm"
                />
                <select
                  value={bmCat}
                  onChange={(e) => setBmCat(e.target.value)}
                  className="px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm"
                >
                  <option value="general_reasoning">general_reasoning</option>
                  <option value="math_reasoning">math_reasoning</option>
                  <option value="reading_comprehension">reading_comprehension</option>
                  <option value="question_answering">question_answering</option>
                  <option value="coding">coding</option>
                </select>
              </div>
              <input
                value={bmDesc}
                onChange={(e) => setBmDesc(e.target.value)}
                placeholder="Short description and license notes"
                className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm"
              />
              <textarea
                rows={4}
                value={bmJsonl}
                onChange={(e) => setBmJsonl(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-xs font-mono"
              />
              <div className="flex items-center justify-between">
                <span className="text-xs text-[var(--muted)]">{bmFeedback}</span>
                <button type="submit" className="px-4 py-2 rounded-xl bg-blue-600 text-white text-sm font-medium">
                  Validate & Publish
                </button>
              </div>
            </form>
          </div>
        )}

        {/* EVALUATION LAB */}
        {nav === "lab" && (
          <div className="space-y-6">
            <div>
              <h2 className="text-2xl font-bold">Evaluation Lab</h2>
              <p className="text-sm text-[var(--muted)]">
                Run reproducible benchmark evaluations with metrics, Wilson confidence intervals, bias warnings, and SHA-256 passports.
              </p>
            </div>
            <form onSubmit={handleRunEval} className="glass-card p-6 grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              <div className="space-y-1">
                <label className="text-xs text-[var(--muted)]">Model Repository</label>
                <select
                  value={evalModel}
                  onChange={(e) => setEvalModel(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm"
                >
                  {models.map((m) => (
                    <option key={m.repo_id} value={m.repo_id}>{m.repo_id}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs text-[var(--muted)]">Benchmark</label>
                <select
                  value={evalBench}
                  onChange={(e) => setEvalBench(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm"
                >
                  {benchmarks.map((b) => (
                    <option key={b.slug} value={b.slug}>{b.name} ({b.sample_count})</option>
                  ))}
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs text-[var(--muted)]">Execution Mode</label>
                <select
                  value={evalMode}
                  onChange={(e) => setEvalMode(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm"
                >
                  <option value="simulated_demo">simulated_demo (labelled smoke test)</option>
                  <option value="auto">auto (HF Inference if configured)</option>
                  <option value="hf_inference">hf_inference (requires HF_TOKEN)</option>
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs text-[var(--muted)]">Sample Limit</label>
                <input
                  type="number"
                  min={1}
                  max={200}
                  value={evalSamples}
                  onChange={(e) => setEvalSamples(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm"
                />
              </div>
              <div className="space-y-1">
                <label className="text-xs text-[var(--muted)]">Random Seed</label>
                <input
                  type="number"
                  value={evalSeed}
                  onChange={(e) => setEvalSeed(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm"
                />
              </div>
              <div className="flex items-end">
                <button
                  type="submit"
                  disabled={runningEval}
                  className="w-full py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 text-white font-medium hover:opacity-95 disabled:opacity-50"
                >
                  {runningEval ? "Evaluating..." : "Run Evaluation"}
                </button>
              </div>
            </form>

            {latestRun && (
              <div className="glass-card p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                      <h3 className="font-bold text-lg">{latestRun.experiment_name}</h3>
                    </div>
                    <p className="text-xs text-[var(--muted)]">
                      Mode: <span className="text-amber-300 font-medium">{latestRun.execution_mode}</span> • Tier: {latestRun.result_tier} • Samples: {latestRun.sample_count} • Seed: {latestRun.random_seed}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => handleVerifyPassport(latestRun.id)}
                      className="text-xs px-3 py-1.5 rounded-lg border border-blue-500/40 text-blue-300 hover:bg-blue-500/10"
                    >
                      Verify Passport SHA-256
                    </button>
                    <a
                      href={`${API_BASE}/api/v1/evaluations/${latestRun.id}/report?format=markdown`}
                      className="text-xs px-3 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center gap-1"
                    >
                      <Download className="w-3.5 h-3.5" /> Report (.md)
                    </a>
                    <a
                      href={`${API_BASE}/api/v1/evaluations/${latestRun.id}/report?format=csv`}
                      className="text-xs px-3 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center gap-1"
                    >
                      <Download className="w-3.5 h-3.5" /> CSV
                    </a>
                    <a
                      href={`${API_BASE}/api/v1/evaluations/${latestRun.id}/report?format=json`}
                      target="_blank"
                      rel="noreferrer"
                      className="text-xs px-3 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] flex items-center gap-1"
                    >
                      <Download className="w-3.5 h-3.5" /> JSON
                    </a>
                  </div>
                </div>

                {passportVerifyMsg && (
                  <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300">
                    {passportVerifyMsg}
                  </div>
                )}

                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
                  {Object.values(latestRun.metrics_json || {}).map((m) => (
                    <div key={m.key} className="p-3 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)]">
                      <p className="text-[11px] text-[var(--muted)]">{m.name}</p>
                      <p className="text-xl font-bold mt-0.5">{m.unit === "ratio" ? `${(m.value * 100).toFixed(1)}%` : `${m.value}`}</p>
                      <p className="text-[10px] text-[var(--muted)]">{m.unit}</p>
                    </div>
                  ))}
                </div>

                {latestRun.bias_report_json?.findings && latestRun.bias_report_json.findings.length > 0 && (
                  <div className="space-y-2">
                    <h4 className="text-xs font-semibold uppercase tracking-wide text-[var(--muted)]">Bias & Quality Flags</h4>
                    <div className="grid md:grid-cols-2 gap-2">
                      {latestRun.bias_report_json.findings.map((f) => (
                        <div key={f.code} className="p-3 rounded-xl bg-amber-500/5 border border-amber-500/20 text-xs">
                          <span className="font-semibold text-amber-300">[{f.severity.toUpperCase()}] {f.title}</span>
                          <p className="text-[var(--muted)] mt-0.5">{f.explanation}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* COMPARE MODELS */}
        {nav === "compare" && (
          <div className="space-y-6">
            <div>
              <h2 className="text-2xl font-bold">Model Comparison Studio</h2>
              <p className="text-sm text-[var(--muted)]">Compare runs side-by-side with automatic warnings when seeds, modes, or sample sizes differ.</p>
            </div>
            <div className="glass-card p-5 flex flex-wrap items-end gap-3">
              <div className="space-y-1 flex-1 min-w-52">
                <label className="text-xs text-[var(--muted)]">Model A</label>
                <select value={cmpModelA} onChange={(e) => setCmpModelA(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm">
                  {models.map((m) => <option key={m.repo_id} value={m.repo_id}>{m.repo_id}</option>)}
                </select>
              </div>
              <div className="space-y-1 flex-1 min-w-52">
                <label className="text-xs text-[var(--muted)]">Model B</label>
                <select value={cmpModelB} onChange={(e) => setCmpModelB(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm">
                  {models.map((m) => <option key={m.repo_id} value={m.repo_id}>{m.repo_id}</option>)}
                </select>
              </div>
              <button onClick={handleCompare} className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 text-white text-sm font-medium">
                Compare
              </button>
            </div>

            {cmpData && (
              <div className="space-y-4">
                {cmpData.configuration_warnings.map((w, i) => (
                  <div key={i} className="glass-card p-3 border-amber-500/40 text-xs text-amber-300">{w}</div>
                ))}
                {compareChartData.length > 0 ? (
                  <div className="glass-card p-5 h-80">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={compareChartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4a" />
                        <XAxis dataKey="benchmark" stroke="#94a3b8" fontSize={12} />
                        <YAxis domain={[0, 1]} stroke="#94a3b8" fontSize={12} />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey={cmpModelA.split("/").pop() || cmpModelA} fill="#3b82f6" radius={[6, 6, 0, 0]} />
                        <Bar dataKey={cmpModelB.split("/").pop() || cmpModelB} fill="#8b5cf6" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <div className="glass-card p-6 text-sm text-[var(--muted)]">
                    No completed evaluations found for these models yet. Run both in the Evaluation Lab first.
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* LEADERBOARDS */}
        {nav === "leaderboards" && (
          <div className="space-y-4">
            <div>
              <h2 className="text-2xl font-bold">Transparent Leaderboard</h2>
              <p className="text-sm text-[var(--muted)]">Simulated demo runs are explicitly tagged and separated from official/community results.</p>
            </div>
            <div className="glass-card overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="border-b border-[var(--border)] text-xs text-[var(--muted)]">
                  <tr>
                    <th className="p-3">Rank</th>
                    <th className="p-3">Model</th>
                    <th className="p-3">Benchmark</th>
                    <th className="p-3">Metric</th>
                    <th className="p-3">Score</th>
                    <th className="p-3">N</th>
                    <th className="p-3">Tier</th>
                    <th className="p-3">Passport</th>
                  </tr>
                </thead>
                <tbody>
                  {[...evaluations]
                    .filter((e) => e.status === "completed")
                    .sort((a, b) => (b.primary_score ?? 0) - (a.primary_score ?? 0))
                    .map((r, i) => (
                      <tr key={r.id} className="border-b border-[var(--border)]/60 hover:bg-[var(--surface-elevated)]">
                        <td className="p-3 font-mono">#{i + 1}</td>
                        <td className="p-3 font-medium">{r.model_repo_id}</td>
                        <td className="p-3">{r.benchmark_slug}</td>
                        <td className="p-3 text-xs">{r.primary_metric_name}</td>
                        <td className="p-3 font-bold text-blue-400">
                          {r.primary_score !== null ? `${(r.primary_score * 100).toFixed(1)}%` : "—"}
                        </td>
                        <td className="p-3">{r.sample_count}</td>
                        <td className="p-3">
                          <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300">
                            {r.result_tier}
                          </span>
                        </td>
                        <td className="p-3 font-mono text-[11px] text-[var(--muted)]">
                          {r.passport_json?.passport_sha256?.slice(0, 10) || "—"}…
                        </td>
                      </tr>
                    ))}
                  {evaluations.length === 0 && (
                    <tr><td colSpan={8} className="p-6 text-center text-[var(--muted)]">No completed runs yet. Launch one in the Evaluation Lab.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* EXPERIMENTS */}
        {nav === "experiments" && (
          <div className="space-y-4">
            <h2 className="text-2xl font-bold">Experiments & Reproducibility Passports</h2>
            <div className="grid gap-4">
              {evaluations.map((r) => (
                <div key={r.id} className="glass-card p-5 flex flex-wrap items-center justify-between gap-4">
                  <div className="space-y-1">
                    <h3 className="font-semibold">{r.experiment_name}</h3>
                    <p className="text-xs text-[var(--muted)]">
                      {r.model_repo_id} • {r.benchmark_slug} v{r.benchmark_version} • seed={r.random_seed} • mode={r.execution_mode}
                    </p>
                    <p className="font-mono text-[11px] text-[var(--muted)]">
                      SHA-256: {r.passport_json?.passport_sha256 || "n/a"}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <a href={`${API_BASE}/api/v1/evaluations/${r.id}/report?format=markdown`} className="text-xs px-3 py-1.5 rounded-lg border border-[var(--border)]">Markdown</a>
                    <a href={`${API_BASE}/api/v1/evaluations/${r.id}/report?format=json`} target="_blank" rel="noreferrer" className="text-xs px-3 py-1.5 rounded-lg border border-[var(--border)]">JSON</a>
                    <a href={`${API_BASE}/api/v1/evaluations/${r.id}/report?format=csv`} className="text-xs px-3 py-1.5 rounded-lg border border-[var(--border)]">CSV</a>
                  </div>
                </div>
              ))}
              {evaluations.length === 0 && (
                <div className="glass-card p-6 text-sm text-[var(--muted)]">No experiments tracked yet.</div>
              )}
            </div>
          </div>
        )}

        {/* RESEARCH INSIGHTS */}
        {nav === "insights" && (
          <div className="space-y-4">
            <h2 className="text-2xl font-bold">Research Insights</h2>
            <p className="text-sm text-[var(--muted)]">Grounded strictly in recorded evaluation metrics — zero fabricated claims.</p>
            <div className="grid gap-4">
              {evaluations.map((r) => (
                <div key={r.id} className="glass-card p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold">{r.model_repo_id} on {r.benchmark_slug}</h3>
                    <span className="text-xs text-[var(--muted)]">{r.execution_mode}</span>
                  </div>
                  <div className="grid md:grid-cols-2 gap-3 text-xs">
                    <div className="p-3 rounded-xl bg-emerald-500/5 border border-emerald-500/20 space-y-1">
                      <p className="font-semibold text-emerald-400">Strengths</p>
                      {(r.insights_json?.strengths || []).length > 0 ? (
                        r.insights_json.strengths!.map((s, i) => <p key={i}>• {s.title}: {s.detail}</p>)
                      ) : <p className="text-[var(--muted)]">None above threshold.</p>}
                    </div>
                    <div className="p-3 rounded-xl bg-amber-500/5 border border-amber-500/20 space-y-1">
                      <p className="font-semibold text-amber-400">Weaknesses & Warnings</p>
                      {[...(r.insights_json?.weaknesses || []).map((w) => `${w.title}: ${w.detail}`),
                        ...(r.insights_json?.warnings || []).map((w) => w.message)].slice(0, 4).map((msg, i) => (
                        <p key={i}>• {msg}</p>
                      ))}
                    </div>
                  </div>
                </div>
              ))}
              {evaluations.length === 0 && (
                <div className="glass-card p-6 text-sm text-[var(--muted)]">Run an evaluation to generate grounded insights.</div>
              )}
            </div>
          </div>
        )}

        {/* COMMUNITY */}
        {nav === "community" && (
          <div className="space-y-6">
            <div>
              <h2 className="text-2xl font-bold">Community Contributions</h2>
              <p className="text-sm text-[var(--muted)]">Submit datasets, benchmarks, or evaluations for peer review. Unverified submissions never overwrite trusted results.</p>
            </div>
            <form onSubmit={handleCreateSubmission} className="glass-card p-6 space-y-3">
              <div className="grid md:grid-cols-3 gap-3">
                <input required value={subTitle} onChange={(e) => setSubTitle(e.target.value)} placeholder="Submission title" className="px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm" />
                <select value={subType} onChange={(e) => setSubType(e.target.value)} className="px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm">
                  <option value="benchmark">benchmark</option>
                  <option value="dataset">dataset</option>
                  <option value="evaluation">evaluation</option>
                </select>
                <input required value={subAuthor} onChange={(e) => setSubAuthor(e.target.value)} placeholder="Your handle" className="px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm" />
              </div>
              <textarea required rows={3} value={subDesc} onChange={(e) => setSubDesc(e.target.value)} placeholder="Describe methodology, licence, and source..." className="w-full px-3 py-2 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] text-sm" />
              <div className="flex items-center justify-between">
                <span className="text-xs text-[var(--muted)]">{subFeedback}</span>
                <button type="submit" className="px-4 py-2 rounded-xl bg-blue-600 text-white text-sm font-medium">Submit for Review</button>
              </div>
            </form>

            <div className="grid gap-3">
              {submissions.map((s) => (
                <div key={s.id} className="glass-card p-4 flex items-center justify-between gap-4">
                  <div>
                    <p className="font-semibold text-sm">{s.title}</p>
                    <p className="text-xs text-[var(--muted)]">{s.submission_type} • by {s.author}</p>
                  </div>
                  <span className="text-[11px] px-2.5 py-1 rounded-full bg-blue-500/15 text-blue-300">{s.status}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* DOCUMENTATION */}
        {nav === "docs" && (
          <div className="space-y-6">
            <h2 className="text-2xl font-bold">Documentation & Metric Registry</h2>
            <div className="glass-card p-5 space-y-2 text-sm text-[var(--muted)]">
              <p><strong className="text-[var(--text)]">GitHub Repository:</strong>{" "}
                <a href="https://github.com/ghouseahmed226-debug/OPEN-BENCH" className="text-blue-400 hover:underline" target="_blank" rel="noreferrer">
                  https://github.com/ghouseahmed226-debug/OPEN-BENCH
                </a>
              </p>
              <p><strong className="text-[var(--text)]">Hugging Face Profile:</strong>{" "}
                <a href="https://huggingface.co/ghouseahmed" className="text-violet-400 hover:underline" target="_blank" rel="noreferrer">
                  https://huggingface.co/ghouseahmed
                </a>
              </p>
              <p><strong className="text-[var(--text)]">Interactive OpenAPI Docs:</strong>{" "}
                <a href={`${API_BASE}/docs`} className="text-blue-400 hover:underline" target="_blank" rel="noreferrer">
                  {API_BASE}/docs
                </a>
              </p>
            </div>
            <div className="grid md:grid-cols-2 gap-4">
              {metricsCatalog.map((m) => (
                <div key={m.key} className="glass-card p-4 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-sm">{m.name}</span>
                    <span className="font-mono text-[11px] text-blue-400">{m.key} ({m.unit})</span>
                  </div>
                  <p className="text-xs text-[var(--muted)]">{m.definition}</p>
                  <p className="text-[11px] text-amber-300/80">Limitation: {m.limitations}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
