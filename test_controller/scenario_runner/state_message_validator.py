"""T02 state_message_validity validator.

See ``specs/api-contracts.md`` -> "Scenario Runner validators"
(``validate_state_message(state) -> ValidationResult``) and
``standards/vda5050_test_coverage.md`` -> T02 for the objective, steps, and
pass criteria this module implements: every State message published during a
mission must be schema-valid, for the whole duration of the mission - not
just the first or last one observed.

Note on duplication: this module ports (does not import) the trailing-comma
tolerant schema loading approach used elsewhere in this project (e.g.
``order_sender.schema_loader``, ``scenario_runner.factsheet_validator`` from
VDA-010), because those live on unmerged sibling branches at the time this
was written. ``state.schema.json`` does not have the trailing-comma defect
(see ``specs/schemas/vda5050-3.0.0/README.md``), so this loader is simpler -
plain ``json.loads``, no stripping needed.
"""

import functools
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema

logger = logging.getLogger(__name__)

# test_controller/scenario_runner/state_message_validator.py -> repo root is
# three levels up.
_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STATE_SCHEMA_PATH = _REPO_ROOT / "specs" / "schemas" / "vda5050-3.0.0" / "state.schema.json"


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating one incoming VDA 5050 message or message sequence.

    Attributes:
        valid: Whether the message(s) satisfy this validator's rule.
        errors: Human-readable reasons when ``valid`` is False; empty
            otherwise.
    """

    valid: bool
    errors: list[str] = field(default_factory=list)


@functools.lru_cache(maxsize=None)
def _load_state_schema(schema_path: Path) -> dict[str, Any]:
    """Load the State schema (strict JSON - no known trailing-comma defect)."""
    return json.loads(schema_path.read_text(encoding="utf-8"))


def _make_validator(schema_path: Path) -> jsonschema.protocols.Validator:
    """Build a Draft-appropriate validator for the State schema."""
    schema = _load_state_schema(schema_path)
    validator_cls = jsonschema.validators.validator_for(schema)
    validator_cls.check_schema(schema)
    return validator_cls(schema)


def validate_state_message(
    state: dict[str, Any],
    schema_path: Path | None = None,
) -> ValidationResult:
    """Validate one State message against the VDA 5050 3.0.0 schema.

    Matches the ``validate_state_message(state) -> ValidationResult``
    signature from ``specs/api-contracts.md``. Required fields include
    ``powerSupply``, ``instantActionStates``, ``operatingMode``, and
    ``safetyState`` (see ``standards/vda5050_test_coverage.md`` -> T02).
    Note: ``mobileRobotPosition``, also named in that pass-criteria wording,
    is *not* in the normative schema's top-level ``required`` array (it is a
    defined but optional property) - this validator follows the normative
    schema, not the prose summary, per ``AGENTS.md``'s vendored-schemas
    precedence rule.

    Args:
        state: The State message to validate.
        schema_path: Optional override of the vendored schema file path.

    Returns:
        ``ValidationResult(valid=True)`` if schema-valid, otherwise
        ``ValidationResult(valid=False, errors=...)`` listing every schema
        violation.
    """
    path = schema_path if schema_path is not None else DEFAULT_STATE_SCHEMA_PATH
    validator = _make_validator(path)
    errors = sorted(validator.iter_errors(state), key=lambda err: err.json_path)
    if errors:
        return ValidationResult(
            valid=False,
            errors=[f"{err.json_path}: {err.message}" for err in errors],
        )
    return ValidationResult(valid=True)


def validate_mission_state_messages(
    states: list[dict[str, Any]],
    schema_path: Path | None = None,
) -> ValidationResult:
    """Judge T02 (``state_message_validity``) across an entire mission.

    Args:
        states: Every State message observed during the mission, in receipt
            order. Must be non-empty - a mission with no observed State
            messages cannot be judged schema-valid "for the duration of the
            mission" (there was no duration observed at all).
        schema_path: Optional override of the vendored schema file path.

    Returns:
        ``ValidationResult(valid=True)`` only if every observed State message
        is schema-valid. ``ValidationResult(valid=False, errors=...)``
        otherwise, with one error entry per invalid State message (prefixed
        by its position and ``headerId`` for easy correlation with logs).
    """
    if not states:
        return ValidationResult(
            valid=False,
            errors=["No State message observed during the mission"],
        )

    failures: list[str] = []
    for index, state in enumerate(states):
        result = validate_state_message(state, schema_path=schema_path)
        if not result.valid:
            header_id = state.get("headerId", "?")
            failures.append(
                f"State[{index}] (headerId={header_id}): " + "; ".join(result.errors)
            )

    if failures:
        return ValidationResult(valid=False, errors=failures)

    logger.info("T02 state_message_validity: PASS", extra={"state_count": len(states)})
    return ValidationResult(valid=True)
