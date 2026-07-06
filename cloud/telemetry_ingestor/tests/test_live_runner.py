"""Tests for telemetry_ingestor.live_runner's argument parsing."""

from telemetry_ingestor.live_runner import _parse_args


def test_parse_args_uses_default_mqtt_host_and_port() -> None:
    args = _parse_args(
        [
            "--run-id",
            "run-1",
            "--gcp-project",
            "proj",
            "--pubsub-topic",
            "vda5050-telemetry",
            "--manufacturer",
            "acme",
            "--serial-number",
            "amr-01",
        ]
    )

    assert args.mqtt_host == "localhost"
    assert args.mqtt_port == 1883


def test_parse_args_overrides_mqtt_host_and_port() -> None:
    args = _parse_args(
        [
            "--run-id",
            "run-1",
            "--gcp-project",
            "proj",
            "--pubsub-topic",
            "vda5050-telemetry",
            "--manufacturer",
            "acme",
            "--serial-number",
            "amr-01",
            "--mqtt-host",
            "mosquitto",
            "--mqtt-port",
            "1884",
        ]
    )

    assert args.mqtt_host == "mosquitto"
    assert args.mqtt_port == 1884
