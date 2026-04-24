# Multi-Cloud Alert Correlation Engine

> A unified security alert aggregation system that ingests, normalizes, and deduplicates real-time alerts from AWS, Azure, and GCP into a single observable pipeline — with a live Next.js dashboard.

---

## Problem

Security teams operating across multiple clouds face a critical problem — the same threat can fire duplicate alerts from **AWS GuardDuty**, **Azure Monitor**, and **GCP Security Command Center** simultaneously, creating noise and delaying response.

## Solution

A Python-based correlation engine that:

- **Polls** all three cloud providers on a configurable interval
- **Normalizes** every alert into a common schema (severity, resource, region, fingerprint)
- **Deduplicates** using SHA-256 fingerprints within a sliding time window
- **Exposes** unified data as Prometheus metrics
- **Visualizes** alert volume, severity distribution, and dedup rate in a live Next.js dashboard
- **Accepts** external alerts via a FastAPI webhook (single + batch)
- **Supports** Grafana dashboards via Prometheus scraping

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Correlation Engine                          │
│                                                                 │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────────────┐  │
│  │ AWSCollector │  │ AzureCollector│  │    GCPCollector      │  │
│  │ (GuardDuty)  │  │ (Monitor/KQL) │  │    (SCC)             │  │
│  └──────┬───────┘  └──────┬────────┘  └──────────┬───────────┘  │
│         └─────────────────┼──────────────────────┘              │
│                           ▼                                      │
│                    ┌─────────────┐                               │
│                    │  Normalizer │  common schema                │
│                    └──────┬──────┘                               │
│                           ▼                                      │
│                  ┌─────────────────┐                             │
│                  │  Deduplicator   │  fingerprint window         │
│                  └──────┬──────────┘                             │
│                         ▼                                        │
│            ┌────────────────────────────┐                        │
│            │  AlertStore (ring buffer)  │  in-memory, 500 max   │
│            └────────────┬───────────────┘                        │
│                         │                                        │
│            ┌────────────┴───────────────┐                        │
│            ▼                            ▼                        │
│  Prometheus Metrics :8000     FastAPI REST API :8080             │
│                               /api/alerts                        │
│                               /api/stats                         │
│                               /webhook/alert                     │
└─────────────────────────────────────────────────────────────────┘
         │                              │
         ▼                              ▼
   Prometheus :9090          Next.js Dashboard :3000
   Grafana    :3001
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
| API | FastAPI · Uvicorn |
| Dashboard | Next.js 14 · React 18 · TypeScript · Tailwind CSS · Chart.js |
| Grafana | Grafana 10 (optional, via Docker Compose) |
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

### 2. Run the engine

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux / macOS
pip install -r requirements.txt
py -m src.main
```

### 3. Run the Next.js dashboard

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** — dashboard auto-refreshes every 3 seconds.

### 4. Run with Docker Compose (engine + Prometheus + Grafana)

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| Next.js dashboard | http://localhost:3000 |
| Engine API + webhook | http://localhost:8080/docs |
| Prometheus metrics | http://localhost:8000/metrics |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3001 (admin / admin) |

---

## Dashboard

The Next.js dashboard (`frontend/`) connects to the Python engine at `:8080` via proxy rewrites — no CORS issues, no extra config.

Features:
- **Stat cards** — total ingested, active unique, dedup rate, pipeline errors
- **Provider chart** — doughnut breakdown by AWS / Azure / GCP / Webhook
- **Severity chart** — horizontal bar: critical → informational
- **Alert feed** — live table with search + provider + severity filters
- **Send test alert** — webhook form baked into the dashboard

To point the dashboard at a different backend:

```bash
# frontend/.env.local
BACKEND_URL=http://your-engine-host:8080
```

---

## Configuration

All settings via environment variables (see `.env.example`):

| Variable | Default | Description |
|---|---|---|
| `POLL_INTERVAL_SECONDS` | `60` | Seconds between collection cycles |
| `DEDUP_WINDOW_SECONDS` | `3600` | Deduplication window (1 hour) |
| `METRICS_PORT` | `8000` | Prometheus scrape port |
| `API_PORT` | `8080` | FastAPI + dashboard API port |
| `AWS_MOCK_MODE` | `true` | Use mock data instead of live GuardDuty |
| `AZURE_MOCK_MODE` | `true` | Use mock data instead of live Azure Monitor |
| `GCP_MOCK_MODE` | `true` | Use mock data instead of live SCC |

### Enabling live cloud connections

**AWS GuardDuty**
```env
AWS_MOCK_MODE=false
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
```
Requires `guardduty:ListDetectors` + `guardduty:ListFindings` + `guardduty:GetFindings` IAM permissions.

**Azure Monitor**
```env
AZURE_MOCK_MODE=false
AZURE_TENANT_ID=...
AZURE_CLIENT_ID=...
AZURE_CLIENT_SECRET=...
AZURE_SUBSCRIPTION_ID=...
AZURE_WORKSPACE_ID=...        # Log Analytics workspace ID
```
Service principal needs **Log Analytics Reader** on the workspace.

**GCP Security Command Center**
```env
GCP_MOCK_MODE=false
GCP_PROJECT_ID=my-project
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
```
Service account needs **Security Center Findings Viewer** role.

---

## Webhook API

Push alerts from any external system into the pipeline on demand.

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

Valid `severity` values: `critical`, `high`, `medium`, `low`, `informational`  
Valid `provider` values: `aws`, `azure`, `gcp`, `webhook`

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
│   ├── store/
│   │   └── alert_store.py       # Thread-safe ring buffer + stats
│   └── api/
│       ├── webhook.py           # FastAPI app + webhook endpoints
│       └── routes.py            # /api/alerts, /api/stats, / routes
├── frontend/                    # Next.js 14 dashboard
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx             # Main dashboard (client, 3s polling)
│   │   └── globals.css
│   ├── components/
│   │   ├── Header.tsx
│   │   ├── StatCards.tsx
│   │   ├── Charts.tsx
│   │   ├── AlertTable.tsx
│   │   ├── WebhookForm.tsx
│   │   └── Toast.tsx
│   ├── lib/
│   │   ├── api.ts               # Typed fetch wrappers
│   │   └── types.ts             # Alert, Stats interfaces
│   ├── next.config.js           # Proxy /api/* → :8080
│   └── package.json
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

---

> **This project is actively being updated** — features, integrations, and documentation are continuously evolving.
