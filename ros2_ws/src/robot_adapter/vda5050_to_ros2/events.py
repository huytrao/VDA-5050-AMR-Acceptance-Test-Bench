"""Event handoff types shared by VDA 5050 adapter directions."""

from __future__ import annotations

from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class OrderRejection:
    """Order rejection that can later be surfaced through VDA 5050 State errors."""

    order_id: str
    order_update_id: int | None
    reason_code: str
    description: str


class AdapterEventStore:
    """Thread-safe in-memory event store for adapter-side rejections.

    The future `ros2_to_vda5050` node can replace or read this surface to publish VDA 5050
    `State.errors[]` without coupling State publication into the order-to-Nav2 node.
    """

    def __init__(self) -> None:
        self._rejections: list[OrderRejection] = []
        self._lock = Lock()

    def record_order_rejection(self, rejection: OrderRejection) -> None:
        """Record an order rejection event.

        Args:
            rejection: Structured rejection detail.
        """

        with self._lock:
            self._rejections.append(rejection)

    def list_order_rejections(self) -> list[OrderRejection]:
        """Return a snapshot of recorded order rejections."""

        with self._lock:
            return list(self._rejections)

    def drain_order_rejections(self) -> list[OrderRejection]:
        """Return and clear recorded order rejections."""

        with self._lock:
            rejections = list(self._rejections)
            self._rejections.clear()
            return rejections
