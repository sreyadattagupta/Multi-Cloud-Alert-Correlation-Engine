import logging
from typing import List

from prometheus_client import Counter, Gauge, Histogram, start_http_server

from src.models.alert import NormalizedAlert

logger = logging.getLogger(__name__)

alerts_ingested_total = Counter(
    "cloud_alerts_ingested_total",
    "Total number of alerts ingested",
    ["provider", "severity"],
)

alerts_deduplicated_total = Counter(
    "cloud_alerts_deduplicated_total",
    "Total number of duplicate alerts suppressed",
    ["provider"],
)

alerts_active_gauge = Gauge(
    "cloud_alerts_active",
    "Current number of unique active alerts in dedup window",
    ["provider", "severity"],
)

dedup_rate_gauge = Gauge(
    "cloud_alerts_dedup_rate",
    "Current deduplication rate (0-1)",
)

alert_processing_seconds = Histogram(
    "cloud_alert_processing_seconds",
    "Time spent processing a poll cycle",
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0],
)

pipeline_errors_total = Counter(
    "cloud_pipeline_errors_total",
    "Total pipeline errors by component",
    ["component"],
)


def start_metrics_server(port: int):
    start_http_server(port)
    logger.info("Prometheus metrics server started on port %d", port)


def record_ingested(alerts: List[NormalizedAlert]):
    for alert in alerts:
        alerts_ingested_total.labels(
            provider=alert.provider.value,
            severity=alert.severity.value,
        ).inc()


def record_deduplicated(alerts: List[NormalizedAlert]):
    for alert in alerts:
        if alert.deduplicated:
            alerts_deduplicated_total.labels(provider=alert.provider.value).inc()


def update_active_gauges(unique_alerts: List[NormalizedAlert]):
    counts: dict = {}
    for alert in unique_alerts:
        key = (alert.provider.value, alert.severity.value)
        counts[key] = counts.get(key, 0) + 1
    for (provider, severity), count in counts.items():
        alerts_active_gauge.labels(provider=provider, severity=severity).set(count)


def update_dedup_rate(rate: float):
    dedup_rate_gauge.set(rate)
