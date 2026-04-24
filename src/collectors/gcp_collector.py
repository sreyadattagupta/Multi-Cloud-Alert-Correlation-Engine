import hashlib
import logging
import random
import uuid
from datetime import datetime, timezone
from typing import List

from src.config import GCPConfig
from src.models.alert import CloudProvider, NormalizedAlert, Severity

logger = logging.getLogger(__name__)

SEVERITY_MAP = {
    "CRITICAL": Severity.CRITICAL,
    "HIGH": Severity.HIGH,
    "MEDIUM": Severity.MEDIUM,
    "LOW": Severity.LOW,
}

MOCK_FINDINGS = [
    ("MALWARE_BAD_DOMAIN", Severity.HIGH, "Instance communicated with domain associated with malware"),
    ("BRUTE_FORCE", Severity.HIGH, "Multiple failed authentication attempts to SSH port"),
    ("CRYPTOMINING", Severity.CRITICAL, "Cryptocurrency mining activity detected on GCE instance"),
    ("ADDED_BINARY_EXECUTED", Severity.MEDIUM, "Binary not part of the original container image was executed"),
    ("EXPOSED_SENSITIVE_DATA", Severity.HIGH, "Sensitive data exposed in Cloud Storage bucket"),
]


def _make_fingerprint(category: str, resource_name: str, project: str) -> str:
    raw = f"gcp:{category}:{resource_name}:{project}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


class GCPCollector:
    def __init__(self, config: GCPConfig):
        self.config = config

    def collect(self) -> List[NormalizedAlert]:
        if self.config.mock_mode:
            return self._collect_mock()
        return self._collect_live()

    def _collect_live(self) -> List[NormalizedAlert]:
        alerts = []
        try:
            from google.cloud import securitycenter
            from google.protobuf.timestamp_pb2 import Timestamp
            import time

            client = securitycenter.SecurityCenterClient()
            org_name = f"projects/{self.config.project_id}"

            one_hour_ago = int(time.time()) - 3600
            ts = Timestamp()
            ts.seconds = one_hour_ago

            filter_str = f'state="ACTIVE" AND event_time >= "{datetime.fromtimestamp(one_hour_ago, tz=timezone.utc).isoformat()}"'

            findings = client.list_findings(
                request={
                    "parent": f"{org_name}/sources/-",
                    "filter": filter_str,
                }
            )

            for finding_result in findings:
                alerts.append(self._normalize(finding_result.finding))

        except Exception as e:
            logger.error("GCP SCC collection failed: %s", e)

        return alerts

    def _normalize(self, finding) -> NormalizedAlert:
        severity_str = str(finding.severity.name) if hasattr(finding.severity, "name") else "MEDIUM"
        severity = SEVERITY_MAP.get(severity_str, Severity.MEDIUM)

        resource_name = finding.resource_name or "unknown"
        category = finding.category or "Unknown"
        project = self.config.project_id or "unknown"

        event_time = finding.event_time
        if hasattr(event_time, "timestamp"):
            timestamp = datetime.fromtimestamp(event_time.timestamp(), tz=timezone.utc)
        else:
            timestamp = datetime.now(timezone.utc)

        return NormalizedAlert(
            alert_id=finding.name or str(uuid.uuid4()),
            fingerprint=_make_fingerprint(category, resource_name, project),
            provider=CloudProvider.GCP,
            severity=severity,
            title=category,
            description=finding.description or "",
            resource_id=resource_name,
            region=project,
            timestamp=timestamp,
            raw={},
            tags={"project": project, "source": str(finding.parent)},
        )

    def _collect_mock(self) -> List[NormalizedAlert]:
        alerts = []
        count = random.randint(0, 3)
        for _ in range(count):
            category, severity, desc = random.choice(MOCK_FINDINGS)
            resource_name = f"//compute.googleapis.com/projects/mock-project/zones/us-central1-a/instances/instance-{uuid.uuid4().hex[:6]}"
            project = "mock-gcp-project"
            alerts.append(
                NormalizedAlert(
                    alert_id=str(uuid.uuid4()),
                    fingerprint=_make_fingerprint(category, resource_name, project),
                    provider=CloudProvider.GCP,
                    severity=severity,
                    title=category,
                    description=desc,
                    resource_id=resource_name,
                    region=project,
                    timestamp=datetime.now(timezone.utc),
                    tags={"mock": "true", "project": project},
                )
            )
        logger.debug("GCP mock collector produced %d alerts", len(alerts))
        return alerts
