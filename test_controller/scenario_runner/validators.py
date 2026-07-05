"""VDA 5050 message validators exposed to the T01–T09 test cases.

Implements the "Scenario Runner validators" contract in
``specs/api-contracts.md``. Validation is performed against the vendored
official schemas in ``specs/schemas/vda5050-3.0.0/`` (ADR-0003: no
hand-written field lists). T03/T04 validators
(``validate_connection_recovery``, ``validate_factsheet``) are separate tasks.
"""

from dataclasses import dataclass, field
from typing import Any, Mapping

from scenario_runner.schema_loader import make_validator


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating one message against a VDA 5050 schema.

    Attributes:
        valid: True if the message satisfied the schema.
        message_type: Schema base name the message was validated against,
            e.g. ``order`` or ``state``.
        errors: Human-readable schema violation details, empty when valid.
    """

    valid: bool
    message_type: str
    errors: tuple[str, ...] = field(default_factory=tuple)


def _validate(message: Mapping[str, Any], message_type: str) -> ValidationResult:
    """Validate a message against the vendored schema for its type.

    Args:
        message: The decoded message payload.
        message_type: Schema base name, e.g. ``order`` or ``state``.

    Returns:
        A ValidationResult listing every schema violation found.
    """
    validator = make_validator(message_type)
    errors = sorted(validator.iter_errors(message), key=lambda e: str(e.json_path))
    details = tuple(f"{error.json_path}: {error.message}" for error in errors)
    return ValidationResult(valid=not details, message_type=message_type, errors=details)


def validate_order_schema(order: Mapping[str, Any]) -> ValidationResult:
    """Validate an Order message against ``order.schema.json``.

    Args:
        order: The decoded Order payload.

    Returns:
        A ValidationResult; ``errors`` lists every violation when invalid.
    """
    return _validate(order, "order")


def validate_state_message(state: Mapping[str, Any]) -> ValidationResult:
    """Validate a State message against ``state.schema.json``.

    Args:
        state: The decoded State payload.

    Returns:
        A ValidationResult; ``errors`` lists every violation when invalid.
    """
    return _validate(state, "state")
