import asyncio
import logging
import signal
import sys
import threading
import time

import uvicorn

import src.api.routes  # registers /api/* and / routes on the app
from src.api.routes import register_store
from src.api.webhook import app as fastapi_app, register_callback
from src.collectors.aws_collector import AWSCollector
from src.collectors.azure_collector import AzureCollector
from src.collectors.gcp_collector import GCPCollector
from src.config import load_config
from src.correlator.deduplicator import Deduplicator
from src.correlator.normalizer import normalize_batch
from src.metrics.prometheus_metrics import (
    alert_processing_seconds,
    pipeline_errors_total,
    record_deduplicated,
    record_ingested,
    start_metrics_server,
    update_active_gauges,
    update_dedup_rate,
)
from src.store.alert_store import AlertStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

_shutdown = threading.Event()
_global_deduplicator: Deduplicator = None
_global_store: AlertStore = None


def _handle_signal(signum, frame):
    logger.info("Shutdown signal received")
    _shutdown.set()


def run_pipeline(config, deduplicator: Deduplicator, store: AlertStore):
    collectors = [
        AWSCollector(config.aws),
        AzureCollector(config.azure),
        GCPCollector(config.gcp),
    ]

    logger.info("Starting poll cycle")
    t0 = time.monotonic()
    with alert_processing_seconds.time():
        all_alerts = []
        for collector in collectors:
            try:
                raw = collector.collect()
                normalized = normalize_batch(raw)
                all_alerts.extend(normalized)
                logger.info("%s: collected %d alerts", collector.__class__.__name__, len(normalized))
            except Exception as e:
                component = collector.__class__.__name__
                logger.error("%s collection error: %s", component, e)
                pipeline_errors_total.labels(component=component).inc()
                store.record_error()

        if all_alerts:
            record_ingested(all_alerts)
            store.record_ingested(len(all_alerts))

        unique = deduplicator.process(all_alerts)
        dedup_count = len(all_alerts) - len(unique)

        record_deduplicated(all_alerts)
        update_active_gauges(unique)

        store.add_unique(unique)
        store.record_deduplicated(dedup_count)

        dedup_stats = deduplicator.stats()
        update_dedup_rate(dedup_stats["dedup_rate"])

        elapsed_ms = (time.monotonic() - t0) * 1000
        store.record_poll(elapsed_ms)

        logger.info(
            "Poll complete: %d raw, %d unique, dedup_rate=%.2f%%",
            len(all_alerts),
            len(unique),
            dedup_stats["dedup_rate"] * 100,
        )


def webhook_alert_handler(alerts):
    normalized = normalize_batch(alerts)
    record_ingested(normalized)
    _global_store.record_ingested(len(normalized))

    unique = _global_deduplicator.process(normalized)
    dedup_count = len(normalized) - len(unique)

    record_deduplicated(normalized)
    update_active_gauges(unique)

    _global_store.add_unique(unique)
    _global_store.record_deduplicated(dedup_count)

    dedup_stats = _global_deduplicator.stats()
    update_dedup_rate(dedup_stats["dedup_rate"])


def main():
    global _global_deduplicator, _global_store

    config = load_config()
    logging.getLogger().setLevel(config.log_level)

    _global_deduplicator = Deduplicator(window_seconds=config.dedup_window_seconds)
    _global_store = AlertStore(maxlen=500)

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    start_metrics_server(config.metrics_port)
    logger.info("Metrics available at http://localhost:%d/metrics", config.metrics_port)

    register_callback(webhook_alert_handler)
    register_store(_global_store)

    def _run_uvicorn():
        # SelectorEventLoop required for uvicorn in non-main thread on Windows
        loop = asyncio.SelectorEventLoop()
        asyncio.set_event_loop(loop)
        try:
            cfg = uvicorn.Config(
                fastapi_app,
                host="0.0.0.0",
                port=config.api_port,
                log_level="warning",
            )
            server = uvicorn.Server(cfg)
            loop.run_until_complete(server.serve())
        except Exception as e:
            logger.error("Uvicorn crashed: %s", e, exc_info=True)
        finally:
            loop.close()

    api_thread = threading.Thread(target=_run_uvicorn, daemon=True)
    api_thread.start()
    time.sleep(1)
    logger.info("Dashboard + API available at http://localhost:%d", config.api_port)

    logger.info(
        "Engine started — poll_interval=%ds dedup_window=%ds",
        config.poll_interval_seconds,
        config.dedup_window_seconds,
    )

    while not _shutdown.is_set():
        try:
            run_pipeline(config, _global_deduplicator, _global_store)
        except Exception as e:
            logger.error("Pipeline cycle error: %s", e)
            pipeline_errors_total.labels(component="pipeline").inc()

        _shutdown.wait(timeout=config.poll_interval_seconds)

    logger.info("Engine stopped")
    sys.exit(0)


if __name__ == "__main__":
    main()
