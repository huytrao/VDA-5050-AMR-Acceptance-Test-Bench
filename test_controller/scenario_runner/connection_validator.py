"""T03 connection_message_validity validator."""

from dataclasses import dataclass, field
from typing import Any

from scenario_runner.schema_loader import make_validator


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating one or more VDA 5050 Connection messages."""

    valid: bool
    errors: list[str] = field(default_factory=list)


def validate_connection_message(connection: dict[str, Any]) -> ValidationResult:
    """Validate one Connection message against the VDA 5050 3.0.0 schema.

    Args:
        connection: Parsed Connection message payload.

    Returns:
        Validation result with all schema violations listed.
    """
    validator = make_validator("connection")
    errors = sorted(validator.iter_errors(connection), key=lambda err: err.json_path)
    if errors:
        return ValidationResult(
            valid=False,
            errors=[f"{err.json_path}: {err.message}" for err in errors],
        )
    return ValidationResult(valid=True)


def validate_connection_messages(connections: list[dict[str, Any]]) -> ValidationResult:
    """Validate all observed Connection messages for T03.

    Args:
        connections: Connection payloads observed during the outage/recovery window.

    Returns:
        Valid only when at least one message was observed and every message is schema-valid.
    """
    if not connections:
        return ValidationResult(
            valid=False,
            errors=["No Connection message observed during the T03 outage/recovery window"],
        )

    failures: list[str] = []
    for index, connection in enumerate(connections):
        result = validate_connection_message(connection)
        if not result.valid:
            header_id = connection.get("headerId", "?")
            failures.append(
                f"Connection[{index}] (headerId={header_id}): " + "; ".join(result.errors)
            )

    if failures:
        return ValidationResult(valid=False, errors=failures)
    return ValidationResult(valid=True)
