import hashlib
import logging
import random
import uuid
from datetime import datetime, timezone
from typing import List

from src.config import AzureConfig
from src.models.alert import CloudProvider, NormalizedAlert, Severity

logger = logging.getLogger(__name__)

SEVERITY_MAP = {
    "High": Severity.HIGH,
    "Medium": Severity.MEDIUM,
    "Low": Severity.LOW,
    "Informational": Severity.INFORMATIONAL,
}

MOCK_ALERTS = [
    ("Suspicious authentication activity", Severity.HIGH, "Multiple failed login attempts from unknown location"),
    ("Unusual subscription-level operation", Severity.MEDIUM, "Role assignment change detected at subscription level"),
    ("Potential SQL injection attempt", Severity.CRITICAL, "SQL injection pattern detected in web application logs"),
    ("Brute force attack detected", Severity.HIGH, "Repeated failed authentication attempts on Azure AD"),
    ("Anonymous IP address activity", Severity.LOW, "Activity from Tor exit node IP detected"),
]


def _make_fingerprint(alert_name: str, resource_id: str, subscription: str) -> str:
    raw = f"azure:{alert_name}:{resource_id}:{subscription}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


class AzureCollector:
    def __init__(self, config: AzureConfig):
        self.config = config

    def collect(self) -> List[NormalizedAlert]:
        if self.config.mock_mode:
            return self._collect_mock()
        return self._collect_live()

    def _collect_live(self) -> List[NormalizedAlert]:
        alerts = []
        try:
            from azure.identity import ClientSecretCredential
            from azure.monitor.query import LogsQueryClient
            import azure.core.exceptions

            credential = ClientSecretCredential(
                tenant_id=self.config.tenant_id,
                client_id=self.config.client_id,
                client_secret=self.config.client_secret,
            )
            client = LogsQueryClient(credential)

            query = """
            SecurityAlert
            | where TimeGenerated >= ago(1h)
            | where AlertSeverity in ('High', 'Medium', 'Low')
            | project AlertName, AlertSeverity, Description, ResourceId, TimeGenerated, SystemAlertId, Entities
            | limit 100
            """

            response = client.query_workspace(
                workspace_id=self.config.workspace_id,
                query=query,
                timespan=None,
            )

            for table in response.tables:
                cols = [c.name for c in table.columns]
                for row in table.rows:
                    record = dict(zip(cols, row))
                    alerts.append(self._normalize(record))

        except Exception as e:
            logger.error("Azure Monitor collection failed: %s", e)

        return alerts

    def _normalize(self, record: dict) -> NormalizedAlert:
        severity = SEVERITY_MAP.get(record.get("AlertSeverity", "Medium"), Severity.MEDIUM)
        resource_id = record.get("ResourceId", "unknown")
        alert_name = record.get("AlertName", "Unknown Alert")
        subscription = self.config.subscription_id or "unknown"

        ts_raw = record.get("TimeGenerated")
        if isinstance(ts_raw, datetime):
            timestamp = ts_raw.replace(tzinfo=timezone.utc) if ts_raw.tzinfo is None else ts_raw
        else:
            timestamp = datetime.now(timezone.utc)

        return NormalizedAlert(
            alert_id=record.get("SystemAlertId", str(uuid.uuid4())),
            fingerprint=_make_fingerprint(alert_name, resource_id, subscription),
            provider=CloudProvider.AZURE,
            severity=severity,
            title=alert_name,
            description=record.get("Description", ""),
            resource_id=resource_id,
            region=subscription,
            timestamp=timestamp,
            raw=record,
            tags={"subscription_id": subscription},
        )

    def _collect_mock(self) -> List[NormalizedAlert]:
        alerts = []
        count = random.randint(0, 3)
        for _ in range(count):
            title, severity, desc = random.choice(MOCK_ALERTS)
            resource_id = f"/subscriptions/mock/resourceGroups/rg-{uuid.uuid4().hex[:4]}/providers/Microsoft.Compute/virtualMachines/vm-{uuid.uuid4().hex[:4]}"
            subscription = "mock-subscription-001"
            alerts.append(
                NormalizedAlert(
                    alert_id=str(uuid.uuid4()),
                    fingerprint=_make_fingerprint(title, resource_id, subscription),
                    provider=CloudProvider.AZURE,
                    severity=severity,
                    title=title,
                    description=desc,
                    resource_id=resource_id,
                    region=subscription,
                    timestamp=datetime.now(timezone.utc),
                    tags={"mock": "true"},
                )
            )
        logger.debug("Azure mock collector produced %d alerts", len(alerts))
        return alerts
