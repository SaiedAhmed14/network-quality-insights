# Network Quality Insights

A local MLOps demo that generates 50,000 synthetic mobile network sessions, trains a drop classifier, registers the model in MLflow, and serves predictions through FastAPI. The model is illustrative and trained only on synthetic data.

## Run the full local stack

Requirements: Docker Desktop with Compose v2 and roughly 4 GB of available memory.

1. Copy `.env.example` to `.env` and set `GRAFANA_PASSWORD` to a local password.
2. Start services with `docker compose up --build`.
3. The trainer generates the dataset, logs parameters, metrics and the dataset artifact, registers the model as `network-drop-predictor`, and assigns its `champion` alias. The API waits for training to finish and loads that registered version.
4. Open the UI at `http://localhost:8080`. The API docs are at `http://localhost:8000/docs`.

| Service | Local address |
| --- | --- |
| MLflow tracking and model registry | http://localhost:5000 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (user `admin`, password from `.env`) |
| Jaeger | http://localhost:16686 |

Try a prediction with `POST /predict` using JSON such as `{"region":"north","operator":"amber","latency_ms":120,"throughput_mbps":40}`. Use `/stats` for process-local prediction counts, `/health` for readiness, and `/metrics` for Prometheus metrics. Send several predictions to create a trace, then select `network-quality-api` in Jaeger. Make repeated requests to populate Grafana charts.

## Run without containers

Create a Python 3.11 virtual environment, install `pip install -e '.[dev]'`, start an MLflow server with a persistent backend and artifact store, then run `python scripts/train.py`. Set `MLFLOW_TRACKING_URI` for the API and start it with `uvicorn app.main:app --port 8000`. For a full local demo, Compose is the supported path because the monitoring and tracing services are containers.

## Design decisions

- The deterministic synthetic generator makes latency, throughput, region and operator influence drop probability. The data has no real subscriber or provider information.
- A scikit-learn pipeline encodes categorical features and scales numeric features before logistic regression. The held-out split is stratified; ROC-AUC, F1 and accuracy are logged.
- MLflow is the source of truth for the registered model. The API resolves the `champion` alias at startup. Promotion is manual in this demo; retraining does not automatically replace a model based on a metric gate.
- Prometheus metrics are process-local counters and histograms. `/stats` is also process-local, so with multiple replicas it is not an aggregate source. Use Prometheus for cross-replica request charts.
- OpenTelemetry exports FastAPI spans by OTLP/HTTP to Jaeger. No secrets or registry credentials are needed for this local example.
- The image uses `python:3.11-slim`, installs only app dependencies and runs as an unprivileged `app` account.

## Kubernetes

`deploy/k8s/core.yaml` contains MLflow with a PVC, a training Job, a two-replica API Deployment, probes, resource requests and limits, and Jaeger. Build the image and load it into your local cluster first (for kind: `kind load docker-image network-quality-insights:local`). Apply the MLflow and Jaeger resources, wait for their services, run the training Job to completion, and then apply the API Deployment. Check `kubectl logs job/train-network-model`, then `kubectl rollout status deploy/network-api`.

The Kubernetes manifest is a local-cluster baseline. The Compose file provides the complete Nginx, Prometheus and Grafana front door and observability stack. For a fully Kubernetes-native setup, add those services or use their Helm charts and configure ingress. Do not expose the MLflow service outside a trusted local cluster.

## Build, lint, test and scan

GitHub Actions runs Ruff, pytest, builds the container, scans it with Trivy for HIGH/CRITICAL findings, and pushes to GHCR on pushes to `main`. The registry push uses the workflow's `GITHUB_TOKEN`; configure package access in GitHub if the repository settings require it.

Run locally with `pip install -e '.[dev]'`, `ruff check app scripts tests`, and `pytest`. To scan an image locally, build it and run `trivy image network-quality-insights:local`.

## Submission evidence

The architecture diagram and runbook are in `docs/`. Capture the MLflow registered model page, Grafana dashboard with requests in flight, and a Jaeger trace after running the stack; save them in `docs/screenshots/`. Screenshots are runtime evidence and cannot be generated from static configuration alone.
