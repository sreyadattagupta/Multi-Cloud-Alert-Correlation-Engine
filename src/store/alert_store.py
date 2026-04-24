import threading
from collections import deque
from datetime import datetime, timezone
from typing import Dict, List

from src.models.alert import CloudProvider, NormalizedAlert, Severity


class AlertStore:
    """
    Thread-safe ring buffer of recent unique alerts plus running totals.
    Shared between the poll pipeline and the webhook handler.
    """

    def __init__(self, maxlen: int = 500):
        self._lock = threading.Lock()
        self._alerts: deque[NormalizedAlert] = deque(maxlen=maxlen)
        self._total_ingested: int = 0
        self._total_deduplicated: int = 0
        self._errors: int = 0
        self._last_poll: datetime = None
        self._poll_duration_ms: float = 0.0

    def add_unique(self, alerts: List[NormalizedAlert]):
        with self._lock:
            for a in alerts:
                self._alerts.appendleft(a)

    def record_ingested(self, count: int):
        with self._lock:
            self._total_ingested += count

    def record_deduplicated(self, count: int):
        with self._lock:
            self._total_deduplicated += count

    def record_error(self):
        with self._lock:
            self._errors += 1

    def record_poll(self, duration_ms: float):
        with self._lock:
            self._last_poll = datetime.now(timezone.utc)
            self._poll_duration_ms = duration_ms

    def get_alerts(self, limit: int = 100, provider: str = None, severity: str = None) -> List[dict]:
        with self._lock:
            results = list(self._alerts)

        if provider:
            results = [a for a in results if a.provider.value == provider]
        if severity:
            results = [a for a in results if a.severity.value == severity]

        return [a.to_dict() for a in results[:limit]]

    def get_stats(self) -> dict:
        with self._lock:
            alerts = list(self._alerts)
            total_ingested = self._total_ingested
            total_dedup = self._total_deduplicated
            errors = self._errors
            last_poll = self._last_poll.isoformat() if self._last_poll else None
            poll_ms = self._poll_duration_ms

        by_provider: Dict[str, int] = {}
        by_severity: Dict[str, int] = {}
        for a in alerts:
            p = a.provider.value
            s = a.severity.value
            by_provider[p] = by_provider.get(p, 0) + 1
            by_severity[s] = by_severity.get(s, 0) + 1

        dedup_rate = round(total_dedup / total_ingested, 4) if total_ingested else 0.0

        return {
            "total_ingested": total_ingested,
            "total_deduplicated": total_dedup,
            "active_unique": len(alerts),
            "dedup_rate": dedup_rate,
            "dedup_rate_pct": round(dedup_rate * 100, 1),
            "errors": errors,
            "last_poll": last_poll,
            "poll_duration_ms": round(poll_ms, 2),
            "by_provider": by_provider,
            "by_severity": by_severity,
        }
