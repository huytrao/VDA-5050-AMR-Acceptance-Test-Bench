"""Runnable entry point: mirror live MQTT telemetry into real Google Cloud Pub/Sub.

Per ADR-0005, this is a passive observer: it subscribes to the order/state/
connection/factsheet MQTT topics for one robot and forwards every message it
sees to a real Pub/Sub topic via ``PubSubEventPublisher``, tagged with a
``runId``. Downstream, native Pub/Sub-to-BigQuery and Pub/Sub-to-Cloud-Storage
subscriptions persist those messages without any custom consumer code (see
``cloud/telemetry_ingestor/README.md``).

This does not replace ``local_backend`` (SQLite-backed) as the source of
truth `run_suite` reads reports from -- it runs alongside it, streaming a
copy of the same live traffic to Google Cloud for durable, queryable
evidence.

Usage::

    python -m telemetry_ingestor.live_runner \\
        --run-id demo-run-001 \\
        --gcp-project fair-yew-499804-r2 \\
        --pubsub-topic vda5050-telemetry \\
        --manufacturer acme --serial-number amr-01
"""

import argparse
import logging
import signal
import sys
import threading
import types

from google.cloud import pubsub_v1
from order_sender.constants import (
    DEFAULT_MQTT_HOST,
    DEFAULT_MQTT_PORT,
    SUBTOPIC_CONNECTION,
    SUBTOPIC_FACTSHEET,
    SUBTOPIC_ORDER,
    SUBTOPIC_STATE,
    build_topic,
)
from telemetry_ingestor.event_publisher import PubSubEventPublisher
from telemetry_ingestor.ingestor import TelemetryIngestor
from telemetry_ingestor.mqtt_subscriber import MqttTelemetrySubscriber, SubscribeError
from telemetry_ingestor.telemetry_store import InMemoryTelemetryStore

logger = logging.getLogger(__name__)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stream live VDA 5050 MQTT telemetry to Google Cloud Pub/Sub."
    )
    parser.add_argument("--run-id", required=True, help="Run identifier tagged on every event.")
    parser.add_argument("--gcp-project", required=True, help="Google Cloud project id.")
    parser.add_argument("--pubsub-topic", required=True, help="Pub/Sub topic name (not the path).")
    parser.add_argument("--manufacturer", required=True, help="Robot manufacturer topic segment.")
    parser.add_argument("--serial-number", required=True, help="Robot serial number topic segment.")
    parser.add_argument("--mqtt-host", default=DEFAULT_MQTT_HOST)
    parser.add_argument("--mqtt-port", type=int, default=DEFAULT_MQTT_PORT)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO)
    args = _parse_args(argv)

    publisher_client = pubsub_v1.PublisherClient()
    topic_path = publisher_client.topic_path(args.gcp_project, args.pubsub_topic)
    event_publisher = PubSubEventPublisher(client=publisher_client, topic_path=topic_path)
    ingestor = TelemetryIngestor(event_publisher, InMemoryTelemetryStore())

    subscriber = MqttTelemetrySubscriber(
        run_id=args.run_id,
        ingestor=ingestor,
        host=args.mqtt_host,
        port=args.mqtt_port,
    )
    topics = [
        build_topic(args.manufacturer, args.serial_number, subtopic)
        for subtopic in (SUBTOPIC_ORDER, SUBTOPIC_STATE, SUBTOPIC_CONNECTION, SUBTOPIC_FACTSHEET)
    ]
    try:
        subscriber.connect_and_subscribe(topics)
    except SubscribeError:
        logger.error("Could not start live telemetry streaming", exc_info=True)
        return 1

    logger.info(
        "Streaming live telemetry to Pub/Sub",
        extra={"run_id": args.run_id, "topic_path": topic_path, "mqtt_topics": topics},
    )

    stop_event = threading.Event()

    def _stop(_signum: int, _frame: types.FrameType | None) -> None:
        stop_event.set()

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)
    stop_event.wait()
    subscriber.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())
