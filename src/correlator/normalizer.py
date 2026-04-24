import logging
from typing import List

from src.models.alert import NormalizedAlert, Severity

logger = logging.getLogger(__name__)

SEVERITY_SCORE = {
    Severity.CRITICAL: 4,
    Severity.HIGH: 3,
    Severity.MEDIUM: 2,
    Severity.LOW: 1,
    Severity.INFORMATIONAL: 0,
}


def normalize_severity_from_score(score: float) -> Severity:
    if score >= 9.0:
        return Severity.CRITICAL
    elif score >= 7.0:
        return Severity.HIGH
    elif score >= 4.0:
        return Severity.MEDIUM
    elif score >= 1.0:
        return Severity.LOW
    return Severity.INFORMATIONAL


def validate_alert(alert: NormalizedAlert) -> bool:
    if not alert.alert_id or not alert.fingerprint:
        logger.warning("Alert missing id or fingerprint, dropping")
        return False
    if not alert.title:
        logger.warning("Alert %s missing title, dropping", alert.alert_id)
        return False
    return True


def normalize_batch(alerts: List[NormalizedAlert]) -> List[NormalizedAlert]:
    valid = [a for a in alerts if validate_alert(a)]
    dropped = len(alerts) - len(valid)
    if dropped:
        logger.info("Dropped %d invalid alerts during normalization", dropped)
    return valid
