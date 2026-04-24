# Multi-Cloud Alert Correlation Engine

> A unified security alert aggregation system that ingests, normalizes, and deduplicates real-time alerts from AWS, Azure, and GCP into a single observable pipeline.

---

## Problem

Security teams operating across multiple clouds face a critical problem — the same threat can fire duplicate alerts from **AWS GuardDuty**, **Azure Monitor**, and **GCP Security Command Center** simultaneously, creating noise and delaying response.

## Solution

A Python-based correlation engine that:

- **Polls** all three cloud providers on a configurable interval
- **Normalizes** every alert into a common schema (severity, resource, region, fingerprint)
- **Deduplicates** using SHA-256 fingerprints within a sliding time window
- **Exposes** unified data as Prometheus metrics
- **Visualizes** alert volume, severity distribution, and dedup rate in Grafana
- **Accepts** external alerts via a FastAPI webhook (single + batch)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Correlation Engine                       │
│                                                             │
│  ┌──────────────┐  ┌───────────────┐  ┌─────────────────┐  │
│  │ AWSCollector │  │ AzureCollector│  │  GCPCollector   │  │
│  │ (GuardDuty)  │  │ (Monitor/KQL) │  │  (SCC)          │  │
│  └──────┬───────┘  └──────┬────────┘  └────────┬────────┘  │
│         └─────────────────┼───────────────────┘            │
│                           ▼                                 │
│                    ┌─────────────┐                          │
│                    │  Normalizer │  common schema           │
│                    └──────┬──────┘                          │
│                           ▼                                 │
│                  ┌─────────────────┐                        │
│                  │  Deduplicator   │  fingerprint window    │
│                  └──────┬──────────┘                        │
│                         ▼                                   │
│               ┌──────────────────────┐                      │
│               │  Prometheus Metrics  │ :8000/metrics        │
│               └──────────────────────┘                      │
│                                                             │
│  FastAPI Webhook  :8080/webhook/alert                       │
└─────────────────────────────────────────────────────────────┘
         │                              │
         ▼                              ▼
   Prometheus :9090              Grafana :3000
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11 |
| AWS | boto3 · AWS GuardDuty |
| Azure | azure-monitor-query · azure-identity |
| GCP | google-cloud-securitycenter |
| Metrics | prometheus-client |
| Dashboard | Grafana 10 |
| API | FastAPI · Uvicorn |
| Container | Docker · Docker Compose |
| Testing | pytest |

---

## Quick Start

### 1. Clone & configure

```bash
git clone <repo-url>
cd multi-cloud-alert-correlation-engine
cp .env.example .env
```

All three collectors default to **mock mode** — no cloud credentials needed to run locally.

### 2. Run with Docker Compose

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| Alert Engine metrics | http://localhost:8000/metrics |
| FastAPI webhook | http://localhost:8080/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (admin / admin) |

### 3. Run locally (without Docker)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.main
```

---

## Configuration

All settings via environment variables (see `.env.example`):

| Variable | Default | Description |
|---|---|---|
| `POLL_INTERVAL_SECONDS` | `60` | Seconds between collection cycles |
| `DEDUP_WINDOW_SECONDS` | `3600` | Deduplication window (1 hour) |
| `METRICS_PORT` | `8000` | Prometheus scrape port |
| `API_PORT` | `8080` | FastAPI webhook port |
| `AWS_MOCK_MODE` | `true` | Use mock data instead of live GuardDuty |
| `AZURE_MOCK_MODE` | `true` | Use mock data instead of live Azure Monitor |
| `GCP_MOCK_MODE` | `true` | Use mock data instead of live SCC |

### Enabling live cloud connections

**AWS**
```env
AWS_MOCK_MODE=false
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
```

**Azure**
```env
AZURE_MOCK_MODE=false
AZURE_TENANT_ID=...
AZURE_CLIENT_ID=...
AZURE_CLIENT_SECRET=...
AZURE_SUBSCRIPTION_ID=...
AZURE_WORKSPACE_ID=...
```

**GCP**
```env
GCP_MOCK_MODE=false
GCP_PROJECT_ID=my-project
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
```

---

## Webhook API

Push alerts from external systems into the pipeline on demand.

**Single alert**
```bash
curl -X POST http://localhost:8080/webhook/alert \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Suspicious login detected",
    "description": "Login from Tor exit node",
    "severity": "high",
    "provider": "webhook",
    "resource_id": "vm-prod-001",
    "region": "us-east-1"
  }'
```

**Batch**
```bash
curl -X POST http://localhost:8080/webhook/alerts/batch \
  -H "Content-Type: application/json" \
  -d '{
    "alerts": [
      {"title": "Alert A", "severity": "critical"},
      {"title": "Alert B", "severity": "medium"}
    ]
  }'
```

Interactive docs: **http://localhost:8080/docs**

---

## Prometheus Metrics

| Metric | Type | Description |
|---|---|---|
| `cloud_alerts_ingested_total` | Counter | Alerts ingested by `provider` + `severity` |
| `cloud_alerts_deduplicated_total` | Counter | Duplicates suppressed by `provider` |
| `cloud_alerts_active` | Gauge | Unique active alerts by `provider` + `severity` |
| `cloud_alerts_dedup_rate` | Gauge | Current dedup rate (0–1) |
| `cloud_alert_processing_seconds` | Histogram | Poll cycle duration |
| `cloud_pipeline_errors_total` | Counter | Pipeline errors by `component` |

---

## Deduplication Design

Each alert gets a **SHA-256 fingerprint** derived from `provider:type:resource_id:region`.

Identical fingerprints within the configurable window (`DEDUP_WINDOW_SECONDS`) are collapsed — the original alert's `dedup_count` increments, the duplicate is discarded. Fingerprints expire after the window, allowing re-entry for genuinely recurring incidents.

---

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

Tests cover:
- Deduplicator: uniqueness, suppression, expiry, stats
- Normalizer: validation, batch filtering
- Webhook: accept/reject, batch, callback invocation

---

## Project Structure

```
.
├── src/
│   ├── main.py                  # Engine entrypoint + poll loop
│   ├── config.py                # Config from env vars
│   ├── models/alert.py          # NormalizedAlert dataclass + enums
│   ├── collectors/
│   │   ├── aws_collector.py     # GuardDuty (live + mock)
│   │   ├── azure_collector.py   # Azure Monitor KQL (live + mock)
│   │   └── gcp_collector.py     # GCP SCC (live + mock)
│   ├── correlator/
│   │   ├── normalizer.py        # Validation + batch normalization
│   │   └── deduplicator.py      # Fingerprint window dedup
│   ├── metrics/
│   │   └── prometheus_metrics.py
│   └── api/
│       └── webhook.py           # FastAPI webhook endpoint
├── tests/
│   ├── test_deduplicator.py
│   ├── test_normalizer.py
│   └── test_webhook.py
├── prometheus/prometheus.yml
├── grafana/
│   ├── provisioning/
│   └── dashboards/alerts_dashboard.json
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```
