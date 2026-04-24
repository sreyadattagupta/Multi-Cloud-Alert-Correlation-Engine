from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"


class CloudProvider(str, Enum):
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"
    WEBHOOK = "webhook"


@dataclass
class NormalizedAlert:
    alert_id: str
    fingerprint: str
    provider: CloudProvider
    severity: Severity
    title: str
    description: str
    resource_id: str
    region: str
    timestamp: datetime
    raw: dict = field(default_factory=dict)
    tags: dict = field(default_factory=dict)
    deduplicated: bool = False
    dedup_count: int = 1

    def to_dict(self) -> dict:
        return {
            "alert_id": self.alert_id,
            "fingerprint": self.fingerprint,
            "provider": self.provider.value,
            "severity": self.severity.value,
            "title": self.title,
            "description": self.description,
            "resource_id": self.resource_id,
            "region": self.region,
            "timestamp": self.timestamp.isoformat(),
            "tags": self.tags,
            "deduplicated": self.deduplicated,
            "dedup_count": self.dedup_count,
        }
