"""Tests for order_sender.constants."""

import pytest

from order_sender import constants


def test_build_topic_produces_vda5050_v3_order_topic() -> None:
    topic = constants.build_topic("acme", "amr-01", constants.SUBTOPIC_ORDER)
    assert topic == "vda5050/v3/acme/amr-01/order"


def test_build_topic_produces_instant_actions_topic() -> None:
    topic = constants.build_topic("acme", "amr-01", constants.SUBTOPIC_INSTANT_ACTIONS)
    assert topic == "vda5050/v3/acme/amr-01/instantActions"


@pytest.mark.parametrize("bad_segment", ["", "a/b", "a+b", "a#b"])
def test_build_topic_rejects_invalid_segments(bad_segment: str) -> None:
    with pytest.raises(ValueError):
        constants.build_topic(bad_segment, "amr-01", constants.SUBTOPIC_ORDER)
