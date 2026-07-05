"""Loads and validates ``standards/acceptance_criteria.yaml``.

Per ``specs/api-contracts.md`` -> "Rules": gate decisions are derived only
from this file - no undocumented pass/fail logic in code. This module is
responsible for turning the YAML into typed ``Rule`` objects and rejecting a
malformed file before it reaches the evaluator.
"""

import logging
from pathlib import Path
from typing import Any

import yaml

from gate_evaluator.constants import DEFAULT_ACCEPTANCE_CRITERIA_PATH
from gate_evaluator.models import Rule

logger = logging.getLogger(__name__)

_REQUIRED_FIELDS = ("rule_id", "test_case", "description", "check", "severity")
_VALID_COMPARATORS = frozenset({"<=", "<", ">=", ">", "=="})


class RulesFileError(Exception):
    """Raised when ``acceptance_criteria.yaml`` is missing or malformed."""


def load_rules(path: Path | None = None) -> list[Rule]:
    """Load and validate every rule in ``acceptance_criteria.yaml``.

    Args:
        path: Path to the criteria file. Defaults to
            ``standards/acceptance_criteria.yaml`` in this repository.

    Returns:
        One ``Rule`` per entry, in file order.

    Raises:
        RulesFileError: If the file is missing, not valid YAML, has no
            top-level ``rules`` list, a rule entry is missing a required
            field, declares a ``threshold`` without a ``comparator`` (or vice
            versa), uses an unknown comparator, or repeats a ``rule_id``.
    """
    criteria_path = path if path is not None else DEFAULT_ACCEPTANCE_CRITERIA_PATH
    if not criteria_path.is_file():
        raise RulesFileError(f"Acceptance criteria file not found: {criteria_path}")

    raw = criteria_path.read_text(encoding="utf-8")
    try:
        document: Any = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise RulesFileError(f"{criteria_path} is not valid YAML: {exc}") from exc

    if not isinstance(document, dict) or "rules" not in document:
        raise RulesFileError(f"{criteria_path} must contain a top-level 'rules' list")

    rules = [
        _parse_rule(entry, index, criteria_path)
        for index, entry in enumerate(document["rules"])
    ]

    seen_rule_ids: set[str] = set()
    for rule in rules:
        if rule.rule_id in seen_rule_ids:
            raise RulesFileError(f"Duplicate rule_id in {criteria_path}: {rule.rule_id}")
        seen_rule_ids.add(rule.rule_id)

    logger.info(
        "Loaded acceptance rules",
        extra={"path": str(criteria_path), "rule_count": len(rules)},
    )
    return rules


def _parse_rule(entry: Any, index: int, source: Path) -> Rule:
    """Parse and validate one rule entry from the criteria document."""
    if not isinstance(entry, dict):
        raise RulesFileError(f"{source}: rules[{index}] is not a mapping")
    missing = [field_name for field_name in _REQUIRED_FIELDS if field_name not in entry]
    if missing:
        raise RulesFileError(
            f"{source}: rules[{index}] is missing required field(s): {missing}"
        )

    threshold = entry.get("threshold")
    comparator = entry.get("comparator")
    if (threshold is None) != (comparator is None):
        raise RulesFileError(
            f"{source}: rule {entry['rule_id']} must declare both 'threshold' "
            "and 'comparator', or neither"
        )
    if comparator is not None and comparator not in _VALID_COMPARATORS:
        raise RulesFileError(
            f"{source}: rule {entry['rule_id']} has unknown comparator "
            f"{comparator!r}; expected one of {sorted(_VALID_COMPARATORS)}"
        )

    return Rule(
        rule_id=entry["rule_id"],
        test_case=entry["test_case"],
        description=entry["description"],
        check=entry["check"],
        severity=entry["severity"],
        threshold=float(threshold) if threshold is not None else None,
        comparator=comparator,
    )
