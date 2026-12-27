# Architecture

```mermaid
flowchart LR
  Browser[Browser form] --> Nginx[Nginx front door]
  Nginx --> API[FastAPI, 2 replicas in Kubernetes]
  API --> Registry[MLflow model registry<br/>champion alias]
  Trainer[Training job<br/>50k synthetic sessions] --> Registry
  API --> Prom[Prometheus scrape /metrics]
  Prom --> Grafana[Grafana dashboard]
  API -. OTLP/HTTP traces .-> Jaeger[Jaeger]
  User[GitHub push] --> CI[Lint, tests, build, Trivy scan]
  CI --> RegistryImage[GHCR image]
  RegistryImage --> K8s[Kubernetes deployment]
```

The API loads a registered scikit-learn pipeline at startup. The training job logs its run and assigns the `champion` alias after registration. For the laptop demo, Docker Compose runs the full stack. `deploy/k8s/core.yaml` covers MLflow, training, the two API replicas and Jaeger; Prometheus, Grafana and the Nginx front door are provisioned by Compose for this assessment implementation.
