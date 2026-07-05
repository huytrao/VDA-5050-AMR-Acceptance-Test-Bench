"""Data model for one streamed telemetry event.

See ``specs/api-contracts.md`` -> "Telemetry Ingestor" and
``adrs/ADR-0005-telemetry-pipeline.md``.
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TelemetryEvent:
    """One MQTT or ROS 2 message observed during a run, tagged for streaming.

    Attributes:
        run_id: The run this event belongs to. Per ADR-0005, every event
            must carry a unique ``runId`` consistently across MQTT metadata,
            Pub/Sub messages, and BigQuery rows.
        source: Where the event came from: ``"mqtt"`` or ``"ros2"``.
        topic: The MQTT topic or ROS 2 topic name the message was observed on.
        payload: The raw message body (already JSON-serializable).
        observed_at: ISO 8601 UTC timestamp of when this ingestor observed
            the message (not necessarily the message's own header timestamp).
    """

    run_id: str
    source: str
    topic: str
    payload: Any
    observed_at: str
