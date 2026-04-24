import time
import uuid
from datetime import datetime, timezone

import pytest

from src.correlator.deduplicator import Deduplicator
from src.models.alert import CloudProvider, NormalizedAlert, Severity


def make_alert(fingerprint: str, provider=CloudProvider.AWS) -> NormalizedAlert:
    return NormalizedAlert(
        alert_id=str(uuid.uuid4()),
        fingerprint=fingerprint,
        provider=provider,
        severity=Severity.HIGH,
        title="Test Alert",
        description="desc",
        resource_id="i-12345",
        region="us-east-1",
        timestamp=datetime.now(timezone.utc),
    )


def test_unique_alerts_pass_through():
    dedup = Deduplicator(window_seconds=60)
    alerts = [make_alert("fp1"), make_alert("fp2"), make_alert("fp3")]
    result = dedup.process(alerts)
    assert len(result) == 3


def test_duplicate_suppressed():
    dedup = Deduplicator(window_seconds=60)
    a1 = make_alert("fp-same")
    a2 = make_alert("fp-same")
    result1 = dedup.process([a1])
    result2 = dedup.process([a2])
    assert len(result1) == 1
    assert len(result2) == 0


def test_dedup_count_increments():
    dedup = Deduplicator(window_seconds=60)
    fp = "fp-count"
    dedup.process([make_alert(fp)])
    dedup.process([make_alert(fp)])
    dedup.process([make_alert(fp)])
    stats = dedup.stats()
    assert stats["total_seen"] == 3
    assert stats["unique_fingerprints"] == 1
    assert stats["deduplicated"] == 2


def test_expiry_allows_reentry():
    dedup = Deduplicator(window_seconds=1)
    a1 = make_alert("fp-expire")
    dedup.process([a1])
    time.sleep(1.1)
    a2 = make_alert("fp-expire")
    result = dedup.process([a2])
    assert len(result) == 1


def test_stats_dedup_rate():
    dedup = Deduplicator(window_seconds=60)
    dedup.process([make_alert("fp1")])
    dedup.process([make_alert("fp1")])
    stats = dedup.stats()
    assert stats["dedup_rate"] == 0.5


def test_empty_input():
    dedup = Deduplicator(window_seconds=60)
    assert dedup.process([]) == []
    assert dedup.stats()["dedup_rate"] == 0.0
