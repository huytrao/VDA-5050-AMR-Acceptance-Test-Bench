"""T07 stale_order_rejection validator.

See ``specs/api-contracts.md`` -> "Scenario Runner validators" and
``standards/vda5050_test_coverage.md`` -> T07 for the objective, steps, and
pass criteria this module implements.

Steps (T07): send order update N, then resend an update with a lower
``orderUpdateId``. Pass criteria: the stale update is rejected (not applied);
the robot continues executing the newer order. This module does not itself
send the stale update — that is ``order_sender.send_order(order_id=...,
order_update_id=...)`` overriding the update id below the last sent value
(already supported by ``order_sender``, see its ``sender.py``, on the
unmerged ``feature/VDA-001-order-sender-mqtt-publisher`` branch). This module
only judges the robot's State messages observed *after* the stale resend.
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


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


def validate_stale_order_rejected(
    last_applied_update_id: int,
    stale_update_id: int,
    states_after_stale_resend: Sequence[dict[str, Any]],
) -> ValidationResult:
    """Judge whether a robot correctly rejected a stale ``orderUpdateId`` (T07).

    Args:
        last_applied_update_id: The ``orderUpdateId`` the robot was executing
            before the stale resend (the "newer order" from the test steps).
        stale_update_id: The out-of-sequence ``orderUpdateId`` that was
            resent; by construction of the test, ``stale_update_id <
            last_applied_update_id``.
        states_after_stale_resend: Every State message observed after the
            stale resend was published, in receipt order. Must be
            non-empty — the test needs at least one observation to judge
            anything.

    Returns:
        ``ValidationResult(valid=True)`` if every observed State reports an
        ``orderUpdateId`` at or above ``last_applied_update_id`` (i.e. the
        robot never regressed to the stale update and kept executing the
        newer order). ``ValidationResult(valid=False, errors=...)`` if any
        State reports the stale update id (or anything below
        ``last_applied_update_id``), or if no State was observed at all.

    Raises:
        ValueError: If ``stale_update_id`` is not below
            ``last_applied_update_id`` — that would not be a stale update by
            the test's own definition (T07 steps).
    """
    if stale_update_id >= last_applied_update_id:
        raise ValueError(
            f"stale_update_id ({stale_update_id}) must be below "
            f"last_applied_update_id ({last_applied_update_id}) to be a stale "
            "update per T07's definition"
        )

    if not states_after_stale_resend:
        return ValidationResult(
            valid=False,
            errors=["No State message observed after the stale resend"],
        )

    regressions = [
        state["orderUpdateId"]
        for state in states_after_stale_resend
        if state["orderUpdateId"] < last_applied_update_id
    ]
    if regressions:
        return ValidationResult(
            valid=False,
            errors=[
                f"Robot regressed to orderUpdateId(s) {regressions} after the "
                f"stale resend of {stale_update_id}; expected it to stay at "
                f"or above {last_applied_update_id}"
            ],
        )

    logger.info("T07 stale_order_rejection: PASS")
    return ValidationResult(valid=True)
