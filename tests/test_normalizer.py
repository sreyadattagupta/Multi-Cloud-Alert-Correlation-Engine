import uuid
from datetime import datetime, timezone

import pytest

from src.correlator.normalizer import normalize_batch, validate_alert
from src.models.alert import CloudProvider, NormalizedAlert, Severity


def make_alert(**kwargs) -> NormalizedAlert:
    defaults = dict(
        alert_id=str(uuid.uuid4()),
        fingerprint="fp123",
        provider=CloudProvider.AWS,
        severity=Severity.HIGH,
        title="Test Alert",
        description="desc",
        resource_id="r-1",
        region="us-east-1",
        timestamp=datetime.now(timezone.utc),
    )
    defaults.update(kwargs)
    return NormalizedAlert(**defaults)


def test_valid_alert_passes():
    assert validate_alert(make_alert()) is True


def test_missing_id_fails():
    assert validate_alert(make_alert(alert_id="")) is False


def test_missing_fingerprint_fails():
    assert validate_alert(make_alert(fingerprint="")) is False


def test_missing_title_fails():
    assert validate_alert(make_alert(title="")) is False


def test_normalize_batch_drops_invalid():
    alerts = [
        make_alert(),
        make_alert(title=""),
        make_alert(fingerprint=""),
        make_alert(),
    ]
    result = normalize_batch(alerts)
    assert len(result) == 2


def test_normalize_batch_empty():
    assert normalize_batch([]) == []
