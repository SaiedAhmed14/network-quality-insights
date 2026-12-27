Runtime screenshots are not included because this workspace does not have Docker or Kubernetes available to start the services. After `docker compose up --build`, capture:

- `mlflow-registry.png`: MLflow model registry showing `network-drop-predictor` and the `champion` alias.
- `grafana-under-load.png`: Network quality API dashboard after sending repeated `/predict` requests.
- `jaeger-predict-trace.png`: a `network-quality-api` trace created by a `/predict` request.

Keep captures in this directory and update the assessment submission before presenting.
