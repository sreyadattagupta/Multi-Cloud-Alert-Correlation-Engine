import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AWSConfig:
    region: str = os.getenv("AWS_REGION", "us-east-1")
    access_key_id: Optional[str] = os.getenv("AWS_ACCESS_KEY_ID")
    secret_access_key: Optional[str] = os.getenv("AWS_SECRET_ACCESS_KEY")
    mock_mode: bool = os.getenv("AWS_MOCK_MODE", "true").lower() == "true"


@dataclass
class AzureConfig:
    tenant_id: Optional[str] = os.getenv("AZURE_TENANT_ID")
    client_id: Optional[str] = os.getenv("AZURE_CLIENT_ID")
    client_secret: Optional[str] = os.getenv("AZURE_CLIENT_SECRET")
    subscription_id: Optional[str] = os.getenv("AZURE_SUBSCRIPTION_ID")
    workspace_id: Optional[str] = os.getenv("AZURE_WORKSPACE_ID")
    mock_mode: bool = os.getenv("AZURE_MOCK_MODE", "true").lower() == "true"


@dataclass
class GCPConfig:
    project_id: Optional[str] = os.getenv("GCP_PROJECT_ID")
    credentials_file: Optional[str] = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    mock_mode: bool = os.getenv("GCP_MOCK_MODE", "true").lower() == "true"


@dataclass
class AppConfig:
    poll_interval_seconds: int = int(os.getenv("POLL_INTERVAL_SECONDS", "60"))
    dedup_window_seconds: int = int(os.getenv("DEDUP_WINDOW_SECONDS", "3600"))
    metrics_port: int = int(os.getenv("METRICS_PORT", "8000"))
    api_port: int = int(os.getenv("API_PORT", "8080"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    aws: AWSConfig = field(default_factory=AWSConfig)
    azure: AzureConfig = field(default_factory=AzureConfig)
    gcp: GCPConfig = field(default_factory=GCPConfig)


def load_config() -> AppConfig:
    return AppConfig()
