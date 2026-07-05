"""gate_evaluator — applies acceptance_criteria.yaml, emits PASS/FAIL + rollback advice.

See ``cloud/gate_evaluator/README.md`` and ``specs/api-contracts.md`` -> "Gate
Evaluator".
"""

from gate_evaluator.constants import NO_KNOWN_GOOD_VERSION
from gate_evaluator.evaluator import evaluate
from gate_evaluator.models import GateResult, Rule, RuleFailure
from gate_evaluator.release_ledger import (
    InMemoryReleaseLedger,
    ReleaseLedger,
    ReleaseRecord,
)
from gate_evaluator.rules_loader import RulesFileError, load_rules

__all__ = [
    "GateResult",
    "InMemoryReleaseLedger",
    "NO_KNOWN_GOOD_VERSION",
    "ReleaseLedger",
    "ReleaseRecord",
    "Rule",
    "RuleFailure",
    "RulesFileError",
    "evaluate",
    "load_rules",
]
