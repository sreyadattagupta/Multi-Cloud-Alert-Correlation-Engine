import hashlib
import logging
import random
import uuid
from datetime import datetime, timezone
from typing import List

from src.config import AWSConfig
from src.models.alert import CloudProvider, NormalizedAlert, Severity

logger = logging.getLogger(__name__)

SEVERITY_MAP = {
    "High": Severity.HIGH,
    "Medium": Severity.MEDIUM,
    "Low": Severity.LOW,
    "Informational": Severity.INFORMATIONAL,
}

MOCK_FINDING_TYPES = [
    ("UnauthorizedAccess:EC2/SSHBruteForce", Severity.HIGH, "SSH brute force attack detected on EC2 instance"),
    ("Recon:IAMUser/MaliciousIPCaller", Severity.MEDIUM, "API call from known malicious IP"),
    ("CryptoCurrency:EC2/BitcoinTool.B!DNS", Severity.HIGH, "EC2 instance querying bitcoin-related domain"),
    ("Trojan:EC2/BlackholeTraffic", Severity.CRITICAL, "EC2 instance communicating with blackhole IP"),
    ("Policy:IAMUser/RootCredentialUsage", Severity.MEDIUM, "Root credentials used for API call"),
]


def _make_fingerprint(finding_type: str, resource_id: str, region: str) -> str:
    raw = f"aws:{finding_type}:{resource_id}:{region}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


class AWSCollector:
    def __init__(self, config: AWSConfig):
        self.config = config
        self._client = None

    def _get_client(self):
        if self._client is None:
            import boto3
            self._client = boto3.client(
                "guardduty",
                region_name=self.config.region,
                aws_access_key_id=self.config.access_key_id,
                aws_secret_access_key=self.config.secret_access_key,
            )
        return self._client

    def collect(self) -> List[NormalizedAlert]:
        if self.config.mock_mode:
            return self._collect_mock()
        return self._collect_live()

    def _collect_live(self) -> List[NormalizedAlert]:
        alerts = []
        try:
            client = self._get_client()
            detectors = client.list_detectors().get("DetectorIds", [])
            if not detectors:
                logger.warning("No GuardDuty detectors found in region %s", self.config.region)
                return []

            detector_id = detectors[0]
            paginator = client.get_paginator("list_findings")
            pages = paginator.paginate(
                DetectorId=detector_id,
                FindingCriteria={
                    "Criterion": {
                        "service.archived": {"Eq": ["false"]},
                        "updatedAt": {"GreaterThanOrEqual": str(int(datetime.now(timezone.utc).timestamp() - 3600) * 1000)},
                    }
                },
            )

            finding_ids = []
            for page in pages:
                finding_ids.extend(page.get("FindingIds", []))

            if not finding_ids:
                return []

            findings_resp = client.get_findings(DetectorId=detector_id, FindingIds=finding_ids[:50])
            for f in findings_resp.get("Findings", []):
                alerts.append(self._normalize(f))

        except Exception as e:
            logger.error("AWS GuardDuty collection failed: %s", e)

        return alerts

    def _normalize(self, finding: dict) -> NormalizedAlert:
        severity_val = finding.get("Severity", 5.0)
        if severity_val >= 7.0:
            severity = Severity.HIGH
        elif severity_val >= 4.0:
            severity = Severity.MEDIUM
        else:
            severity = Severity.LOW

        resource = finding.get("Resource", {})
        resource_id = (
            resource.get("InstanceDetails", {}).get("InstanceId")
            or resource.get("AccessKeyDetails", {}).get("AccessKeyId")
            or finding.get("Id", "unknown")
        )

        finding_type = finding.get("Type", "Unknown")
        region = finding.get("Region", self.config.region)

        return NormalizedAlert(
            alert_id=finding.get("Id", str(uuid.uuid4())),
            fingerprint=_make_fingerprint(finding_type, resource_id, region),
            provider=CloudProvider.AWS,
            severity=severity,
            title=finding_type,
            description=finding.get("Description", ""),
            resource_id=resource_id,
            region=region,
            timestamp=datetime.fromisoformat(finding.get("UpdatedAt", datetime.now(timezone.utc).isoformat())),
            raw=finding,
            tags={"account_id": finding.get("AccountId", ""), "type": finding_type},
        )

    def _collect_mock(self) -> List[NormalizedAlert]:
        alerts = []
        count = random.randint(0, 3)
        for _ in range(count):
            finding_type, severity, desc = random.choice(MOCK_FINDING_TYPES)
            resource_id = f"i-{uuid.uuid4().hex[:8]}"
            region = random.choice(["us-east-1", "us-west-2", "eu-west-1"])
            alerts.append(
                NormalizedAlert(
                    alert_id=str(uuid.uuid4()),
                    fingerprint=_make_fingerprint(finding_type, resource_id, region),
                    provider=CloudProvider.AWS,
                    severity=severity,
                    title=finding_type,
                    description=desc,
                    resource_id=resource_id,
                    region=region,
                    timestamp=datetime.now(timezone.utc),
                    tags={"mock": "true", "type": finding_type},
                )
            )
        logger.debug("AWS mock collector produced %d alerts", len(alerts))
        return alerts
