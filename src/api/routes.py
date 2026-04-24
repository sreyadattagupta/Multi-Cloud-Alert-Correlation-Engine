from pathlib import Path
from typing import Optional

from fastapi import Query
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from src.api.webhook import app
from src.store.alert_store import AlertStore

_store: Optional[AlertStore] = None

FRONTEND_DIR = Path(__file__).parent.parent.parent / "frontend"


def register_store(store: AlertStore):
    global _store
    _store = store


def _get_store() -> AlertStore:
    if _store is None:
        raise RuntimeError("AlertStore not registered")
    return _store


@app.get("/api/alerts")
def list_alerts(
    limit: int = Query(default=100, ge=1, le=500),
    provider: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
):
    return _get_store().get_alerts(limit=limit, provider=provider, severity=severity)


@app.get("/api/stats")
def get_stats():
    return _get_store().get_stats()


@app.get("/", response_class=FileResponse)
def serve_frontend():
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return HTMLResponse("<h1>Frontend not found</h1>", status_code=404)
