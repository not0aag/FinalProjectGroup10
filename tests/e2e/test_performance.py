"""Performance checks using repeated samples and percentiles."""

from __future__ import annotations

import statistics
import time

import pytest
import requests

pytestmark = pytest.mark.performance


def _percentile(samples: list[float], pct: float) -> float:
    ordered = sorted(samples)
    index = min(len(ordered) - 1, max(0, round((pct / 100) * (len(ordered) - 1))))
    return ordered[index]


def test_health_response_time(live_base_url: str) -> None:
    samples: list[float] = []
    for _ in range(20):
        started = time.perf_counter()
        response = requests.get(f"{live_base_url}/health", timeout=5)
        samples.append(time.perf_counter() - started)
        assert response.status_code == 200

    p95 = _percentile(samples, 95)
    median = statistics.median(samples)
    assert median < 0.2
    assert p95 < 0.5
