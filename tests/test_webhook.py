import pytest
from fastapi.testclient import TestClient

from src.api.webhook import app, register_callback
from src.models.alert import NormalizedAlert

client = TestClient(app)

captured_alerts: list = []


def capturing_callback(alerts):
    captured_alerts.extend(alerts)


register_callback(capturing_callback)


def setup_function():
    captured_alerts.clear()


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_single_alert_accepted():
    payload = {
        "title": "Suspicious login",
        "description": "Login from unknown IP",
        "severity": "high",
        "provider": "webhook",
        "resource_id": "vm-001",
        "region": "us-east-1",
    }
    resp = client.post("/webhook/alert", json=payload)
    assert resp.status_code == 202
    data = resp.json()
    assert data["accepted"] == 1
    assert len(data["alert_ids"]) == 1


def test_callback_invoked():
    payload = {"title": "Test alert", "severity": "medium"}
    client.post("/webhook/alert", json=payload)
    assert len(captured_alerts) == 1
    assert captured_alerts[0].title == "Test alert"


def test_batch_alerts_accepted():
    payload = {
        "alerts": [
            {"title": "Alert A", "severity": "high"},
            {"title": "Alert B", "severity": "low"},
            {"title": "Alert C", "severity": "critical"},
        ]
    }
    resp = client.post("/webhook/alerts/batch", json=payload)
    assert resp.status_code == 202
    assert resp.json()["accepted"] == 3


def test_empty_title_rejected():
    payload = {"title": "", "severity": "high"}
    resp = client.post("/webhook/alert", json=payload)
    assert resp.status_code == 422


def test_batch_empty_list_rejected():
    resp = client.post("/webhook/alerts/batch", json={"alerts": []})
    assert resp.status_code == 422


def test_invalid_severity_rejected():
    payload = {"title": "Alert", "severity": "ultra-critical"}
    resp = client.post("/webhook/alert", json=payload)
    assert resp.status_code == 422
