"""Loader for the vendored VDA 5050 3.0.0 JSON Schema files.

The vendored files in ``specs/schemas/vda5050-3.0.0/`` are the normative
validation source, but three of them (``order``, ``factsheet``,
``visualization``) contain an upstream trailing-comma defect that makes them
invalid strict JSON (see that folder's README). Per the README, the files must
not be hand-edited; this module instead strips trailing commas — outside of
string literals — before parsing.
"""

import functools
import json
import logging
from pathlib import Path
from typing import Any

import jsonschema

logger = logging.getLogger(__name__)

SCHEMA_VERSION = "3.0.0"

# test_controller/order_sender/schema_loader.py -> repo root is three levels up.
_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCHEMA_DIR = _REPO_ROOT / "specs" / "schemas" / f"vda5050-{SCHEMA_VERSION}"


def strip_trailing_commas(text: str) -> str:
    """Remove trailing commas before ``}`` / ``]`` outside string literals.

    Tolerates the upstream authoring defect in the vendored VDA 5050 schemas
    without altering commas that appear inside JSON strings (descriptions,
    examples).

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
def _load_schema_cached(schema_path: Path) -> dict[str, Any]:
    """Load one schema file, tolerating trailing commas (cached per path)."""
    raw = schema_path.read_text(encoding="utf-8")
    try:
        schema: dict[str, Any] = json.loads(raw)
    except json.JSONDecodeError:
        logger.info(
            "Schema %s is not strict JSON; retrying with trailing commas stripped",
            schema_path.name,
        )
        schema = json.loads(strip_trailing_commas(raw))
    return schema


def load_schema(message_type: str, schema_dir: Path | None = None) -> dict[str, Any]:
    """Load a vendored VDA 5050 schema by message type.

    Args:
        message_type: Schema file stem, e.g. ``order`` or ``instantActions``.
        schema_dir: Directory containing the vendored ``*.schema.json`` files.
            Defaults to ``specs/schemas/vda5050-3.0.0/`` in this repository.

    Returns:
        The parsed JSON Schema document.

    Raises:
        FileNotFoundError: If the schema file does not exist.
        json.JSONDecodeError: If the file is unparseable even after stripping
            trailing commas.
    """
    directory = schema_dir if schema_dir is not None else DEFAULT_SCHEMA_DIR
    schema_path = directory / f"{message_type}.schema.json"
    if not schema_path.is_file():
        raise FileNotFoundError(f"VDA 5050 schema not found: {schema_path}")
    return _load_schema_cached(schema_path)


def make_validator(
    message_type: str, schema_dir: Path | None = None
) -> jsonschema.protocols.Validator:
    """Build a Draft 2020-12 validator for one VDA 5050 message type.

    Args:
        message_type: Schema file stem, e.g. ``order`` or ``instantActions``.
        schema_dir: Optional override of the vendored schema directory.

    Returns:
        A ``jsonschema`` validator instance for the loaded schema.
    """
    schema = load_schema(message_type, schema_dir=schema_dir)
    validator_cls = jsonschema.validators.validator_for(schema)
    validator_cls.check_schema(schema)
    return validator_cls(schema)
