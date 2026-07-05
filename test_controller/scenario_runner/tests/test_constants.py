"""Tests for scenario_runner.constants."""

import pytest

from scenario_runner.constants import SUBTOPIC_STATE, build_topic


def test_build_topic_state() -> None:
    assert build_topic("acme", "amr_1", SUBTOPIC_STATE) == "vda5050/v3/acme/amr_1/state"


@pytest.mark.parametrize("bad_segment", ["", "a/b", "a+b", "a#b"])
def test_build_topic_rejects_invalid_segments(bad_segment: str) -> None:
    with pytest.raises(ValueError):
        build_topic("acme", bad_segment, SUBTOPIC_STATE)
