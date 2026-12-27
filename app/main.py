from __future__ import annotations

import os
from collections import Counter
from contextlib import asynccontextmanager
from typing import Literal

import mlflow
import mlflow.sklearn
from fastapi import FastAPI, HTTPException
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import Counter as PromCounter
from prometheus_client import Histogram, make_asgi_app
from pydantic import BaseModel, Field

MODEL_NAME = os.getenv("MODEL_NAME", "network-drop-predictor")
MODEL_ALIAS = os.getenv("MODEL_ALIAS", "champion")
request_count = PromCounter("http_requests_total", "HTTP requests", ["method", "path", "status"])
prediction_count = PromCounter("predictions_total", "Predictions returned", ["dropped"])
request_latency = Histogram("http_request_duration_seconds", "HTTP request duration", ["path"])


class Session(BaseModel):
    region: Literal["north", "south", "east", "west"]
    operator: Literal["amber", "blue", "cedar"]
    latency_ms: float = Field(gt=0, le=1500)
    throughput_mbps: float = Field(gt=0, le=600)


class Prediction(BaseModel):
    dropped: bool
    drop_probability: float
    model: str
    alias: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
    model_uri = f"models:/{MODEL_NAME}@{MODEL_ALIAS}"
    try:
        app.state.model = mlflow.sklearn.load_model(model_uri)
    except Exception as exc:
        raise RuntimeError(f"Could not load registered model {model_uri}: {exc}") from exc
    app.state.counts = Counter()
    yield


app = FastAPI(title="Network Quality Insights", version="0.1.0", lifespan=lifespan)
app.mount("/metrics", make_asgi_app())


@app.middleware("http")
async def record_metrics(request, call_next):
    path = request.url.path
    with request_latency.labels(path).time():
        response = await call_next(request)
    request_count.labels(request.method, path, str(response.status_code)).inc()
    return response


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME, "alias": MODEL_ALIAS}


@app.post("/predict", response_model=Prediction)
def predict(session: Session):
    import pandas as pd

    try:
        values = pd.DataFrame([session.model_dump()])
        probability = float(app.state.model.predict_proba(values)[0][1])
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Model prediction failed: {exc}") from exc
    dropped = probability >= 0.5
    app.state.counts["predictions"] += 1
    app.state.counts["dropped"] += int(dropped)
    prediction_count.labels(str(dropped).lower()).inc()
    return Prediction(dropped=dropped, drop_probability=probability, model=MODEL_NAME, alias=MODEL_ALIAS)


@app.get("/stats")
def stats():
    total = app.state.counts["predictions"]
    dropped = app.state.counts["dropped"]
    return {
        "predictions": total,
        "predicted_dropped": dropped,
        "predicted_drop_rate": dropped / total if total else 0.0,
    }


provider = TracerProvider(
    resource=Resource.create({"service.name": os.getenv("OTEL_SERVICE_NAME", "network-quality-api")})
)
endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
if endpoint:
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=f"{endpoint.rstrip('/')}/v1/traces"))
    )
trace.set_tracer_provider(provider)
FastAPIInstrumentor.instrument_app(app)
