import asyncio
import logging
import signal
import sys
import threading
import time

import uvicorn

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

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

_shutdown = threading.Event()


def _handle_signal(signum, frame):
    logger.info("Shutdown signal received")
    _shutdown.set()


def run_pipeline(config, deduplicator: Deduplicator):
    collectors = [
        AWSCollector(config.aws),
        AzureCollector(config.azure),
        GCPCollector(config.gcp),
    ]

    logger.info("Starting poll cycle")
    with alert_processing_seconds.time():
        all_alerts = []
        for collector in collectors:
            try:
                raw = collector.collect()
                normalized = normalize_batch(raw)
                all_alerts.extend(normalized)
                logger.info(
                    "%s: collected %d alerts",
                    collector.__class__.__name__,
                    len(normalized),
                )
            except Exception as e:
                component = collector.__class__.__name__
                logger.error("%s collection error: %s", component, e)
                pipeline_errors_total.labels(component=component).inc()

        if all_alerts:
            record_ingested(all_alerts)

        unique = deduplicator.process(all_alerts)
        record_deduplicated(all_alerts)
        update_active_gauges(unique)

        stats = deduplicator.stats()
        update_dedup_rate(stats["dedup_rate"])

        logger.info(
            "Poll complete: %d raw, %d unique, dedup_rate=%.2f%%",
            len(all_alerts),
            len(unique),
            stats["dedup_rate"] * 100,
        )


def webhook_alert_handler(alerts):
    """Called by the FastAPI webhook when external alerts arrive."""
    config = load_config()
    deduplicator = _global_deduplicator
    normalized = normalize_batch(alerts)
    record_ingested(normalized)
    unique = deduplicator.process(normalized)
    record_deduplicated(normalized)
    update_active_gauges(unique)
    stats = deduplicator.stats()
    update_dedup_rate(stats["dedup_rate"])


_global_deduplicator: Deduplicator = None


def main():
    global _global_deduplicator

    config = load_config()
    logging.getLogger().setLevel(config.log_level)

    _global_deduplicator = Deduplicator(window_seconds=config.dedup_window_seconds)

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    start_metrics_server(config.metrics_port)
    logger.info("Metrics available at http://localhost:%d/metrics", config.metrics_port)

    register_callback(webhook_alert_handler)

    def _run_uvicorn():
        # Windows requires a SelectorEventLoop in non-main threads
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            uvicorn.run(
                fastapi_app,
                host="0.0.0.0",
                port=config.api_port,
                log_level="warning",
                loop="none",
            )
        except Exception as e:
            logger.error("Uvicorn error: %s", e)
        finally:
            loop.close()

    api_thread = threading.Thread(target=_run_uvicorn, daemon=True)
    api_thread.start()
    time.sleep(1)  # give uvicorn time to bind before first poll
    logger.info("Webhook API available at http://localhost:%d", config.api_port)

    logger.info(
        "Engine started — poll_interval=%ds dedup_window=%ds",
        config.poll_interval_seconds,
        config.dedup_window_seconds,
    )

    while not _shutdown.is_set():
        try:
            run_pipeline(config, _global_deduplicator)
        except Exception as e:
            logger.error("Pipeline cycle error: %s", e)
            pipeline_errors_total.labels(component="pipeline").inc()

        _shutdown.wait(timeout=config.poll_interval_seconds)

    logger.info("Engine stopped")
    sys.exit(0)


if __name__ == "__main__":
    main()
