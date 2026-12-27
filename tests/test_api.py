from fastapi.testclient import TestClient

from app.main import app


class FakeModel:
    def predict_proba(self, frame):
        return [[0.2, 0.8]]


# Avoid a tracking server in unit tests by installing a fake model in the lifespan state.
def test_predict_returns_probability(monkeypatch):
    import mlflow.sklearn
    monkeypatch.setattr(mlflow.sklearn, "load_model", lambda uri: FakeModel())
    with TestClient(app) as client:
        response = client.post("/predict", json={"region": "north", "operator": "amber", "latency_ms": 200, "throughput_mbps": 20})
        assert response.status_code == 200
        assert response.json()["dropped"] is True
        assert response.json()["drop_probability"] == 0.8
        assert client.get("/stats").json()["predictions"] == 1


def test_health_reports_model(monkeypatch):
    import mlflow.sklearn
    monkeypatch.setattr(mlflow.sklearn, "load_model", lambda uri: FakeModel())
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
