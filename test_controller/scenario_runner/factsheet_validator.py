"""T04 factsheet_available validator.

See ``specs/api-contracts.md`` -> "Scenario Runner validators" and
``standards/vda5050_test_coverage.md`` -> T04 for the objective, steps, and
pass criteria this module implements.

Note on duplication: this module ports the trailing-comma-tolerant schema
loader from ``test_controller/order_sender/schema_loader.py`` rather than
importing it, because ``order_sender``'s real implementation lives on an
unmerged sibling branch (``feature/VDA-001-order-sender-mqtt-publisher``) at
the time this was written. Once both branches are merged, this loader should
be consolidated with ``order_sender.schema_loader`` (e.g. moved to a shared
module) instead of kept as two copies.
"""

import functools
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema

logger = logging.getLogger(__name__)

# test_controller/scenario_runner/factsheet_validator.py -> repo root is three
# levels up.
_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FACTSHEET_SCHEMA_PATH = (
    _REPO_ROOT / "specs" / "schemas" / "vda5050-3.0.0" / "factsheet.schema.json"
)

# T04 pass criteria (standards/vda5050_test_coverage.md): Factsheet is
# published and includes these top-level sections, plus load/geometry data
# (covered by the schema's own `required` list under `physicalParameters`).
REQUIRED_FACTSHEET_FIELDS = ("typeSpecification", "physicalParameters")


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating one incoming VDA 5050 message.

    Attributes:
        valid: Whether the message satisfies this validator's rule.
        errors: Human-readable reasons when ``valid`` is False; empty
            otherwise.
    """

    valid: bool
    errors: list[str] = field(default_factory=list)


def _strip_trailing_commas(text: str) -> str:
    """Remove trailing commas before ``}`` / ``]`` outside string literals.

    Tolerates the upstream authoring defect in ``factsheet.schema.json`` (see
    ``specs/schemas/vda5050-3.0.0/README.md``) without altering commas that
    appear inside JSON strings.

    Args:
        text: Raw JSON-like text.

    Returns:
        The text with trailing commas removed; otherwise byte-identical.
    """
    result: list[str] = []
    in_string = False
    escaped = False
    pending_comma_index: int | None = None
    for char in text:
        if in_string:
            result.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            pending_comma_index = None
            result.append(char)
        elif char == ",":
            pending_comma_index = len(result)
            result.append(char)
        elif char in "}]":
            if pending_comma_index is not None:
                del result[pending_comma_index]
            pending_comma_index = None
            result.append(char)
        else:
            if pending_comma_index is not None and not char.isspace():
                pending_comma_index = None
            result.append(char)
    return "".join(result)


@functools.lru_cache(maxsize=None)
def _load_factsheet_schema(schema_path: Path) -> dict[str, Any]:
    """Load the Factsheet schema, tolerating trailing commas (cached)."""
    raw = schema_path.read_text(encoding="utf-8")
    try:
        schema: dict[str, Any] = json.loads(raw)
    except json.JSONDecodeError:
        logger.info(
            "Schema %s is not strict JSON; retrying with trailing commas stripped",
            schema_path.name,
        )
        schema = json.loads(_strip_trailing_commas(raw))
    return schema


def _make_validator(schema_path: Path) -> jsonschema.protocols.Validator:
    """Build a Draft-appropriate validator for the Factsheet schema."""
    schema = _load_factsheet_schema(schema_path)
    validator_cls = jsonschema.validators.validator_for(schema)
    validator_cls.check_schema(schema)
    return validator_cls(schema)


def validate_factsheet(
    factsheet: dict[str, Any] | None,
    schema_path: Path | None = None,
) -> ValidationResult:
    """Validate one Factsheet message against the VDA 5050 3.0.0 schema (T04).

    Args:
        factsheet: The Factsheet message observed on the retained factsheet
            topic, or ``None`` if the scenario timeout elapsed with no
            Factsheet ever observed (see
            ``standards/vda5050_test_coverage.md`` -> T04 steps).
        schema_path: Optional override of the vendored schema file path.

    Returns:
        ``ValidationResult(valid=True)`` if a Factsheet was observed and is
        schema-valid; otherwise ``ValidationResult(valid=False, errors=...)``
        listing every schema violation, or a single error noting no
        Factsheet was observed before the timeout.
    """
    if factsheet is None:
        return ValidationResult(
            valid=False,
            errors=["No Factsheet observed before the scenario timeout"],
        )

    path = schema_path if schema_path is not None else DEFAULT_FACTSHEET_SCHEMA_PATH
    validator = _make_validator(path)
    errors = sorted(validator.iter_errors(factsheet), key=lambda err: err.json_path)
    if errors:
        return ValidationResult(
            valid=False,
            errors=[f"{err.json_path}: {err.message}" for err in errors],
        )

    missing_top_level = [
        field_name for field_name in REQUIRED_FACTSHEET_FIELDS if field_name not in factsheet
    ]
    if missing_top_level:
        return ValidationResult(
            valid=False,
            errors=[f"Missing required top-level field(s): {missing_top_level}"],
        )

    logger.info("T04 factsheet_available: PASS")
    return ValidationResult(valid=True)
