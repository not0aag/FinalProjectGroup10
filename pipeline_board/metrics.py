"""In-process Prometheus metrics for HTTP traffic."""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager

LATENCY_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)


class MetricsRegistry:
    """Thread-safe request counters and latency histograms."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[tuple[str, str, str], int] = defaultdict(int)
        self._latency_sum: dict[tuple[str, str], float] = defaultdict(float)
        self._latency_count: dict[tuple[str, str], int] = defaultdict(int)
        self._latency_buckets: dict[tuple[str, str, str], int] = defaultdict(int)
        self._in_progress = 0

    def inc_in_progress(self) -> None:
        with self._lock:
            self._in_progress += 1

    def dec_in_progress(self) -> None:
        with self._lock:
            self._in_progress = max(0, self._in_progress - 1)

    def observe(self, method: str, endpoint: str, status: int, duration: float) -> None:
        status_label = str(status)
        with self._lock:
            self._requests[(method, endpoint, status_label)] += 1
            key = (method, endpoint)
            self._latency_sum[key] += duration
            self._latency_count[key] += 1
            for bucket in LATENCY_BUCKETS:
                if duration <= bucket:
                    self._latency_buckets[(method, endpoint, _bucket_label(bucket))] += 1
            self._latency_buckets[(method, endpoint, "+Inf")] += 1

    def render(self) -> str:
        lines = [
            "# HELP http_requests_in_progress In-flight HTTP requests.",
            "# TYPE http_requests_in_progress gauge",
        ]
        with self._lock:
            lines.append(f"http_requests_in_progress {self._in_progress}")
            lines.extend(
                [
                    "# HELP http_requests_total Total HTTP requests.",
                    "# TYPE http_requests_total counter",
                ]
            )
            for (method, endpoint, status), count in sorted(self._requests.items()):
                lines.append(
                    "http_requests_total"
                    f'{{method="{method}",endpoint="{endpoint}",status="{status}"}} {count}'
                )
            lines.extend(
                [
                    "# HELP http_request_duration_seconds HTTP request latency.",
                    "# TYPE http_request_duration_seconds histogram",
                ]
            )
            keys = sorted(self._latency_count)
            for method, endpoint in keys:
                for bucket in (*LATENCY_BUCKETS, float("inf")):
                    label = "+Inf" if bucket == float("inf") else _bucket_label(bucket)
                    count = self._latency_buckets[(method, endpoint, label)]
                    lines.append(
                        "http_request_duration_seconds_bucket"
                        f'{{method="{method}",endpoint="{endpoint}",le="{label}"}} {count}'
                    )
                lines.append(
                    "http_request_duration_seconds_sum"
                    f'{{method="{method}",endpoint="{endpoint}"}} '
                    f"{self._latency_sum[(method, endpoint)]:.6f}"
                )
                lines.append(
                    "http_request_duration_seconds_count"
                    f'{{method="{method}",endpoint="{endpoint}"}} '
                    f"{self._latency_count[(method, endpoint)]}"
                )
        lines.append("")
        return "\n".join(lines)

    @contextmanager
    def track(self, method: str, endpoint: str) -> Iterator[dict[str, int]]:
        self.inc_in_progress()
        started = time.perf_counter()
        status_box = {"status": 500}
        try:
            yield status_box
        finally:
            duration = time.perf_counter() - started
            self.observe(method, endpoint, status_box["status"], duration)
            self.dec_in_progress()


def _bucket_label(bucket: float) -> str:
    return f"{bucket:.3f}".rstrip("0").rstrip(".") if bucket >= 0.01 else str(bucket)


REGISTRY = MetricsRegistry()
