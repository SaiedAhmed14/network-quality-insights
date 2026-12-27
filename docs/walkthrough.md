# 15-minute walkthrough

1. **0–2 min:** Explain the goal, synthetic dataset and architecture.
2. **2–5 min:** Show the generator and training pipeline; review the split and logged metrics.
3. **5–7 min:** Show the MLflow run and registered model alias.
4. **7–10 min:** Submit a UI prediction; inspect the API response, validation and health endpoint.
5. **10–12 min:** Show Grafana request rate, p95 latency and errors after generating traffic.
6. **12–14 min:** Open the corresponding request trace in Jaeger and explain the CI image scan.
7. **14–15 min:** Cover the runbook, rollback path, local-demo limits and questions.

Be ready to explain why synthetic results are not evidence of real network performance, why `/stats` is process-local, and how the model alias is rolled back.
