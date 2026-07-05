"""Reads rule descriptions/test-case labels from ``standards/acceptance_criteria.yaml``.

Unlike ``cloud/gate_evaluator/rules_loader.py`` (VDA-006, a different unmerged
branch at the time this was written), this module only extracts the
descriptive metadata ``report_generator`` needs to label a rule in a
rendered report (``description``, ``test_case``) - it does not parse or
validate ``threshold``/``comparator``/``severity``, since this package never
evaluates rules, only renders already-computed outcomes (see
``models.RuleOutcome``, which callers populate from a real gate decision).
"""

from pathlib import Path
from typing import Any, NamedTuple

import yaml

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ACCEPTANCE_CRITERIA_PATH = _REPO_ROOT / "standards" / "acceptance_criteria.yaml"


class RuleInfo(NamedTuple):
    """Descriptive metadata for one rule, keyed by ``rule_id`` elsewhere."""

    description: str
    test_case: str


def load_rule_info(path: Path | None = None) -> dict[str, RuleInfo]:
    """Load ``{rule_id: RuleInfo}`` from ``acceptance_criteria.yaml``.

    Args:
        path: Path to the criteria file. Defaults to
            ``standards/acceptance_criteria.yaml`` in this repository.

    Returns:
        A mapping from every rule's ``rule_id`` to its ``description`` and
        ``test_case``.
    """
    criteria_path = path if path is not None else DEFAULT_ACCEPTANCE_CRITERIA_PATH
    document: dict[str, Any] = yaml.safe_load(criteria_path.read_text(encoding="utf-8"))
    return {
        entry["rule_id"]: RuleInfo(description=entry["description"], test_case=entry["test_case"])
        for entry in document["rules"]
    }
