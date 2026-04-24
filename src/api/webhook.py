import hashlib
import logging
import uuid
from datetime import datetime, timezone
from typing import Callable, List, Optional

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.models.alert import CloudProvider, NormalizedAlert, Severity

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Multi-Cloud Alert Correlation Engine",
    description="Webhook endpoint for pushing external alerts into the correlation pipeline",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_alert_callback: Optional[Callable[[List[NormalizedAlert]], None]] = None


def register_callback(fn: Callable[[List[NormalizedAlert]], None]):
    global _alert_callback
    _alert_callback = fn


class WebhookAlertPayload(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    description: str = Field(default="", max_length=2000)
    severity: Severity = Field(default=Severity.MEDIUM)
    provider: CloudProvider = Field(default=CloudProvider.WEBHOOK)
    resource_id: str = Field(default="unknown", max_length=500)
    region: str = Field(default="unknown", max_length=100)
    tags: dict = Field(default_factory=dict)


class WebhookBatchPayload(BaseModel):
    alerts: List[WebhookAlertPayload] = Field(..., min_length=1, max_length=100)


class AlertResponse(BaseModel):
    accepted: int
    alert_ids: List[str]


def _make_fingerprint(provider: str, title: str, resource_id: str) -> str:
    raw = f"{provider}:{title}:{resource_id}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _to_normalized(payload: WebhookAlertPayload) -> NormalizedAlert:
    alert_id = str(uuid.uuid4())
    return NormalizedAlert(
        alert_id=alert_id,
        fingerprint=_make_fingerprint(payload.provider.value, payload.title, payload.resource_id),
        provider=payload.provider,
        severity=payload.severity,
        title=payload.title,
        description=payload.description,
        resource_id=payload.resource_id,
        region=payload.region,
        timestamp=datetime.now(timezone.utc),
        tags=payload.tags,
    )


@app.post("/webhook/alert", response_model=AlertResponse, status_code=status.HTTP_202_ACCEPTED)
def receive_alert(payload: WebhookAlertPayload):
    alert = _to_normalized(payload)
    if _alert_callback:
        _alert_callback([alert])
    logger.info("Webhook received alert: %s (id=%s)", alert.title, alert.alert_id)
    return AlertResponse(accepted=1, alert_ids=[alert.alert_id])


@app.post("/webhook/alerts/batch", response_model=AlertResponse, status_code=status.HTTP_202_ACCEPTED)
def receive_alerts_batch(payload: WebhookBatchPayload):
    normalized = [_to_normalized(p) for p in payload.alerts]
    if _alert_callback:
        _alert_callback(normalized)
    ids = [a.alert_id for a in normalized]
    logger.info("Webhook received batch of %d alerts", len(normalized))
    return AlertResponse(accepted=len(normalized), alert_ids=ids)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/alerts/stats")
def get_stats():
    return {"message": "See Prometheus metrics at :8000/metrics"}
