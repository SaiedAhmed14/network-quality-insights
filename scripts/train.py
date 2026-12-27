from __future__ import annotations

import os

import mlflow
import mlflow.sklearn
from mlflow.models import infer_signature
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.data import FEATURES, generate_sessions


def main() -> None:
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
    experiment = os.getenv("MLFLOW_EXPERIMENT_NAME", "network-quality")
    model_name = os.getenv("MODEL_NAME", "network-drop-predictor")
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment)
    data = generate_sessions(50_000, seed=42)
    x_train, x_test, y_train, y_test = train_test_split(
        data[FEATURES], data["dropped"], test_size=0.2, random_state=42, stratify=data["dropped"]
    )
    prep = ColumnTransformer([
        ("categorical", OneHotEncoder(handle_unknown="ignore"), ["region", "operator"]),
        ("numeric", StandardScaler(), ["latency_ms", "throughput_mbps"]),
    ])
    model = Pipeline([("features", prep), ("classifier", LogisticRegression(max_iter=500, class_weight="balanced"))])
    with mlflow.start_run(run_name="synthetic-logistic-regression") as run:
        model.fit(x_train, y_train)
        predicted = model.predict(x_test)
        scores = model.predict_proba(x_test)[:, 1]
        mlflow.log_params({"rows": len(data), "seed": 42, "test_fraction": 0.2, "model": "logistic_regression"})
        mlflow.log_metrics({"accuracy": accuracy_score(y_test, predicted), "f1": f1_score(y_test, predicted), "roc_auc": roc_auc_score(y_test, scores)})
        mlflow.log_artifact(_write_dataset(data), artifact_path="data")
        signature = infer_signature(x_test, model.predict(x_test))
        info = mlflow.sklearn.log_model(model, "model", signature=signature, input_example=x_test.head(3))
        registered = mlflow.register_model(info.model_uri, model_name)
        client = mlflow.MlflowClient()
        client.set_registered_model_alias(model_name, "champion", registered.version)
        print(f"Registered {model_name}@champion from run {run.info.run_id}; test ROC-AUC={roc_auc_score(y_test, scores):.4f}")


def _write_dataset(data):
    import tempfile
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8"
    ) as path:
        data.to_csv(path.name, index=False)
    return path.name


if __name__ == "__main__":
    main()
