"""Shared constants for the gate evaluator.

See ``specs/api-contracts.md`` -> "Gate Evaluator" for the ``evaluate`` API
contract and ``adrs/ADR-0008-software-version-deployment.md`` for the
release-ledger / rollback-target semantics this package implements against.
"""

from pathlib import Path
from typing import Final

# cloud/gate_evaluator/constants.py -> repo root is two levels up.
_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ACCEPTANCE_CRITERIA_PATH: Final[Path] = (
    _REPO_ROOT / "standards" / "acceptance_criteria.yaml"
)

DECISION_PASS: Final[str] = "PASS"
DECISION_FAIL: Final[str] = "FAIL"

SEVERITY_BLOCKING: Final[str] = "blocking"

# GATE-001/GATE-002 (checks below) describe the evaluator's own aggregate
# decision (T08_bad_release_detection) and the outer rollback re-run flow
# (T09_rollback_validation) - not a leaf check evaluated against one report.
META_CHECK_ALL_BLOCKING_RULES_PASSED: Final[str] = "all_blocking_rules_passed"
META_CHECK_ROLLBACK_TARGET_PASSES_SUITE: Final[str] = "rollback_target_passes_suite"
META_CHECKS: Final[frozenset[str]] = frozenset(
    {META_CHECK_ALL_BLOCKING_RULES_PASSED, META_CHECK_ROLLBACK_TARGET_PASSES_SUITE}
)

# ADR-0008 Consequences: a FAIL run with no prior PASS for the same robot has
# no rollback target. This sentinel keeps that case an explicit, documented
# value rather than a silent `None` that would look identical to "no
# rollback needed" (the PASS case).
NO_KNOWN_GOOD_VERSION: Final[str] = "NO_KNOWN_GOOD_VERSION"
