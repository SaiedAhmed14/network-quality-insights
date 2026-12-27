from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

REGIONS = ["north", "south", "east", "west"]
OPERATORS = ["amber", "blue", "cedar"]
FEATURES = ["region", "operator", "latency_ms", "throughput_mbps"]


def generate_sessions(n: int = 50_000, seed: int = 42) -> pd.DataFrame:
    """Create reproducible synthetic network sessions with a learnable drop signal."""
    rng = np.random.default_rng(seed)
    region = rng.choice(REGIONS, n, p=[0.28, 0.25, 0.22, 0.25])
    operator = rng.choice(OPERATORS, n)
    latency = np.clip(rng.lognormal(mean=4.15, sigma=0.58, size=n), 8, 1_500)
    throughput = np.clip(rng.gamma(shape=3.0, scale=18.0, size=n), 1, 600)
    region_penalty = pd.Series(region).map({"north": 0.12, "south": 0.0, "east": 0.2, "west": -0.08}).to_numpy()
    operator_penalty = pd.Series(operator).map({"amber": 0.1, "blue": -0.12, "cedar": 0.0}).to_numpy()
    logit = -3.8 + 0.009 * latency - 0.005 * throughput + region_penalty + operator_penalty
    probability = 1.0 / (1.0 + np.exp(-logit))
    dropped = rng.binomial(1, probability)
    start = datetime.now(timezone.utc) - timedelta(days=30)
    timestamps = start + pd.to_timedelta(rng.integers(0, 30 * 24 * 3600, n), unit="s")
    return pd.DataFrame({
        "timestamp": timestamps.astype(str), "region": region, "operator": operator,
        "latency_ms": latency.round(2), "throughput_mbps": throughput.round(2), "dropped": dropped,
    })
