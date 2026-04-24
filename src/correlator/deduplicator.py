import logging
import threading
from datetime import datetime, timezone
from typing import Dict, List, Tuple

from src.models.alert import NormalizedAlert

logger = logging.getLogger(__name__)


class Deduplicator:
    """
    Fingerprint-based deduplication with a sliding time window.
    Alerts with identical fingerprints within the window are collapsed.
    """

    def __init__(self, window_seconds: int = 3600):
        self.window_seconds = window_seconds
        self._seen: Dict[str, Tuple[NormalizedAlert, datetime]] = {}
        self._lock = threading.Lock()

    def process(self, alerts: List[NormalizedAlert]) -> List[NormalizedAlert]:
        now = datetime.now(timezone.utc)
        self._evict_expired(now)

        unique: List[NormalizedAlert] = []
        with self._lock:
            for alert in alerts:
                fp = alert.fingerprint
                if fp in self._seen:
                    existing, first_seen = self._seen[fp]
                    existing.dedup_count += 1
                    existing.deduplicated = True
                    logger.debug(
                        "Deduplicated alert %s (fingerprint=%s, count=%d)",
                        alert.alert_id, fp, existing.dedup_count,
                    )
                else:
                    self._seen[fp] = (alert, now)
                    unique.append(alert)

        return unique

    def _evict_expired(self, now: datetime):
        with self._lock:
            expired = [
                fp for fp, (_, ts) in self._seen.items()
                if (now - ts).total_seconds() > self.window_seconds
            ]
            for fp in expired:
                del self._seen[fp]
        if expired:
            logger.debug("Evicted %d expired fingerprints from dedup cache", len(expired))

    def stats(self) -> dict:
        with self._lock:
            total_seen = sum(a.dedup_count for a, _ in self._seen.values())
            unique_count = len(self._seen)
            dedup_count = total_seen - unique_count
        return {
            "unique_fingerprints": unique_count,
            "total_seen": total_seen,
            "deduplicated": dedup_count,
            "dedup_rate": round(dedup_count / total_seen, 4) if total_seen else 0.0,
        }
