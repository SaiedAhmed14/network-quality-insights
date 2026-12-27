# Runbook

## Deploy with Docker Compose

1. Set `GRAFANA_PASSWORD` in `.env` (copy `.env.example`).
2. Run `docker compose up --build -d` and check `docker compose ps`.
3. Confirm the trainer exited successfully with `docker compose logs trainer`. Confirm `GET http://localhost:8000/health` returns `status: ok`.
4. Open `http://localhost:8080` and submit a prediction. Confirm the result appears.
5. Open MLflow at `http://localhost:5000` and verify the `network-drop-predictor` registry has the `champion` alias. Open Grafana at port 3000 and Jaeger at port 16686.

## Deploy to a local Kubernetes cluster

Build `network-quality-insights:local`, load it into kind or the selected cluster, then apply MLflow and Jaeger resources. Wait for MLflow readiness before running `kubectl apply -f deploy/k8s/core.yaml` (or split/apply the MLflow and Jaeger docs first). Wait for `kubectl wait --for=condition=complete job/train-network-model --timeout=10m` before allowing API pods to start. Check both replicas with `kubectl get pods -l app=network-api`.

## Roll back

For Compose, stop the stack and return to the previous image tag or source revision, then run `docker compose up -d --build`. The MLflow volume persists registered models.

For Kubernetes, restore the previous image tag and run `kubectl rollout undo deployment/network-api`, or set a known image with `kubectl set image deployment/network-api api=network-quality-insights:<tag>`. Confirm the rollout and call `/health` and `/predict` through the service. Keep the MLflow PVC intact during rollback.

## When an alert fires

1. Check Grafana request rate, p95 latency, 5xx rate and prediction volume.
2. Check API health and logs (`docker compose logs api` or `kubectl logs deploy/network-api`). A model load failure usually means the MLflow service or `champion` alias is unavailable.
3. Check MLflow and Jaeger health; inspect a slow or failed request trace in Jaeger.
4. If errors began after a rollout, roll the API back to the previous known-good image. If the model alias changed, point it back to the last known-good registered model version.
5. Confirm health and a sample prediction, then record the cause and recovery in the incident notes.

## Limits

This demo has no alert rules or persistent request aggregation configured. `/stats` resets on restart and is per API process. Prometheus/Grafana charts provide request signals, while alert delivery and production-grade multi-replica model storage need additional setup.
