"""End-to-end API vertical slice tests for OpenBench AI."""
from fastapi.testclient import TestClient
from apps.api.app.main import app


def test_full_vertical_slice():
    with TestClient(app) as client:
        # 1. Health & seed verification
        h = client.get("/api/v1/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"
        assert h.json()["counts"]["benchmarks"] >= 4
        assert h.json()["counts"]["models"] >= 4

        # 2. Metrics catalog
        m = client.get("/api/v1/benchmarks/metrics")
        assert m.status_code == 200
        assert m.json()["count"] >= 10

        # 3. Models list & detail
        models = client.get("/api/v1/models")
        assert models.status_code == 200
        assert len(models.json()) >= 4

        # 4. Run evaluation #1 (deterministic simulated_demo mode)
        ev1 = client.post("/api/v1/evaluations", json={
            "model_repo_id": "HuggingFaceTB/SmolLM2-360M-Instruct",
            "benchmark_slug": "general-reasoning-mini",
            "sample_limit": 12,
            "random_seed": 42,
            "execution_mode": "simulated_demo",
        })
        assert ev1.status_code == 201
        d1 = ev1.json()
        assert d1["status"] == "completed"
        assert d1["execution_mode"] == "simulated_demo"
        assert "accuracy" in d1["metrics_json"]
        assert "passport_sha256" in d1["passport_json"]

        # 5. Run evaluation #2 for comparison
        ev2 = client.post("/api/v1/evaluations", json={
            "model_repo_id": "Qwen/Qwen2.5-0.5B-Instruct",
            "benchmark_slug": "general-reasoning-mini",
            "sample_limit": 12,
            "random_seed": 42,
            "execution_mode": "simulated_demo",
        })
        assert ev2.status_code == 201
        d2 = ev2.json()
        assert d2["status"] == "completed"

        # 6. Verify Reproducibility Passport
        pv = client.get(f"/api/v1/evaluations/{d1['id']}/passport")
        assert pv.status_code == 200
        assert pv.json()["verification"]["valid"] is True

        # 7. Compare models
        cmp_res = client.get(
            "/api/v1/comparisons",
            params={
                "models": "HuggingFaceTB/SmolLM2-360M-Instruct,Qwen/Qwen2.5-0.5B-Instruct",
                "benchmark_slug": "general-reasoning-mini",
            },
        )
        assert cmp_res.status_code == 200
        assert cmp_res.json()["benchmark_count"] == 1

        # 8. Leaderboard & insights
        lb = client.get("/api/v1/leaderboards", params={"benchmark_slug": "general-reasoning-mini"})
        assert lb.status_code == 200
        assert len(lb.json()["entries"]) >= 2

        ins = client.get("/api/v1/insights")
        assert ins.status_code == 200
        assert ins.json()["count"] >= 2

        # 9. Export Markdown, JSON, CSV reports
        rep_md = client.get(f"/api/v1/evaluations/{d1['id']}/report", params={"format": "markdown"})
        assert rep_md.status_code == 200
        assert "OpenBench AI Evaluation Report" in rep_md.text

        rep_json = client.get(f"/api/v1/evaluations/{d1['id']}/report", params={"format": "json"})
        assert rep_json.status_code == 200
        assert rep_json.json()["evaluation_id"] == d1["id"]

        rep_csv = client.get(f"/api/v1/evaluations/{d1['id']}/report", params={"format": "csv"})
        assert rep_csv.status_code == 200
        assert "prompt,expected,prediction" in rep_csv.text

        # 10. Custom benchmark creation + community submission
        bench_slug = "smoke-custom-check"
        cb = client.post("/api/v1/benchmarks", json={
            "name": "Smoke Custom Check",
            "slug": bench_slug,
            "category": "question_answering",
            "samples": [
                {"prompt": "What is 2+2?", "expected_output": "4"},
                {"prompt": "Capital of Japan?", "expected_output": "Tokyo"},
            ],
        })
        assert cb.status_code in (201, 409)

        sub = client.post("/api/v1/community/submissions", json={
            "title": "Sample Community Dataset Proposal",
            "submission_type": "dataset",
            "author": "ghouseahmed",
            "description": "Proposal for adding a multilingual reasoning mini-benchmark.",
        })
        assert sub.status_code == 201
        assert sub.json()["status"] == "pending_review"
