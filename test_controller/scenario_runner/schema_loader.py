"""Tolerant loader for the vendored VDA 5050 3.0.0 JSON Schemas.

The normative schemas live in ``specs/schemas/vda5050-3.0.0/``. Three of them
(order, factsheet, visualization) carry a documented upstream trailing-comma
defect that makes them invalid strict JSON (see that folder's README). Per the
README, the files must not be hand-edited; this module strips trailing commas
at load time instead, only when a strict parse fails.

Note: `order_sender` (VDA-001, on its own feature branch) contains an
equivalent loader. Unify after merge — see
``tasks/VDA-004-t01-order-schema-validity.md`` → Known limitations.
"""

import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import validators
from jsonschema.protocols import Validator

_LOGGER = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCHEMA_DIR = _REPO_ROOT / "specs" / "schemas" / "vda5050-3.0.0"


def strip_trailing_commas(text: str) -> str:
    """Remove trailing commas from otherwise-valid JSON text.

    Scans character by character, tracking string-literal and escape state, so
    commas inside string values (e.g. schema ``description`` prose) are never
    touched. Only a comma whose next non-whitespace character is ``}`` or ``]``
    is dropped.

    Args:
        text: JSON text that may contain trailing commas.

    Returns:
        The text with trailing commas removed.
    """
    out: list[str] = []
    in_string = False
    escaped = False
    pending_comma_index: int | None = None
    for char in text:
        if in_string:
            out.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            pending_comma_index = None
            out.append(char)
            in_string = True
            continue
        if char == ",":
            pending_comma_index = len(out)
            out.append(char)
            continue
        if char in "}]" and pending_comma_index is not None:
            del out[pending_comma_index]
            pending_comma_index = None
            out.append(char)
            continue
        if not char.isspace():
            pending_comma_index = None
        out.append(char)
    return "".join(out)


@lru_cache(maxsize=None)
def _load_schema_cached(schema_path: str) -> dict[str, Any]:
    """Load one schema file, falling back to trailing-comma stripping.

    Args:
        schema_path: Absolute path to the ``.schema.json`` file, as a string
            (so the cache key is hashable).

    Returns:
        The parsed schema document.

    Raises:
        FileNotFoundError: If the schema file does not exist.
        json.JSONDecodeError: If the file is invalid JSON even after
            trailing-comma stripping.
    """
    text = Path(schema_path).read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        _LOGGER.debug(
            "strict JSON parse failed for %s; retrying with trailing commas stripped",
            schema_path,
        )
        return json.loads(strip_trailing_commas(text))


def load_schema(message_type: str, schema_dir: Path | None = None) -> dict[str, Any]:
    """Load the vendored JSON Schema for one VDA 5050 message type.

    Args:
        message_type: Schema base name, e.g. ``order`` or ``state``.
        schema_dir: Directory containing the vendored schemas. Defaults to
            ``specs/schemas/vda5050-3.0.0/`` in this repository.

    Returns:
        The parsed schema document.

    Raises:
        FileNotFoundError: If no schema file exists for ``message_type``.
    """
    directory = schema_dir if schema_dir is not None else DEFAULT_SCHEMA_DIR
    schema_path = directory / f"{message_type}.schema.json"
    if not schema_path.is_file():
        raise FileNotFoundError(f"no vendored schema for message type: {schema_path}")
    return _load_schema_cached(str(schema_path))


def make_validator(message_type: str, schema_dir: Path | None = None) -> Validator:
    """Create a jsonschema validator for one VDA 5050 message type.

    Args:
        message_type: Schema base name, e.g. ``order`` or ``state``.
        schema_dir: Directory containing the vendored schemas. Defaults to
            ``specs/schemas/vda5050-3.0.0/`` in this repository.

    Returns:
        A validator instance for the schema's declared JSON Schema dialect.
    """
    schema = load_schema(message_type, schema_dir)
    validator_cls = validators.validator_for(schema)
    validator_cls.check_schema(schema)
    return validator_cls(schema)
