"""Tests for order_sender.message_builder."""

import pytest

from order_sender import constants, message_builder, schema_loader

WAYPOINT_NODES = [
    {
        "nodeId": "A",
        "sequenceId": 0,
        "released": True,
        "actions": [],
        "nodePosition": {"x": 0.0, "y": 0.0, "mapId": "warehouse"},
    },
    {
        "nodeId": "B",
        "sequenceId": 2,
        "released": True,
        "actions": [],
        "nodePosition": {"x": 5.0, "y": 0.0, "mapId": "warehouse"},
    },
]

WAYPOINT_EDGES = [
    {
        "edgeId": "A-B",
        "sequenceId": 1,
        "released": True,
        "actions": [],
        "maximumSpeed": 0.26,
    }
]


@pytest.fixture()
def builder() -> message_builder.MessageBuilder:
    return message_builder.MessageBuilder("acme", "amr-01")


def test_build_order_is_schema_valid(builder: message_builder.MessageBuilder) -> None:
    message = builder.build_order(WAYPOINT_NODES, WAYPOINT_EDGES)
    validator = schema_loader.make_validator("order")
    assert list(validator.iter_errors(message)) == []


def test_build_order_sets_header_fields(builder: message_builder.MessageBuilder) -> None:
    message = builder.build_order(WAYPOINT_NODES, WAYPOINT_EDGES)
    assert message["version"] == constants.PROTOCOL_VERSION
    assert message["manufacturer"] == "acme"
    assert message["serialNumber"] == "amr-01"
    assert message["timestamp"].endswith("Z")


def test_header_id_increments_per_order_message(
    builder: message_builder.MessageBuilder,
) -> None:
    first = builder.build_order(WAYPOINT_NODES)
    second = builder.build_order(WAYPOINT_NODES)
    assert (first["headerId"], second["headerId"]) == (0, 1)


def test_header_id_sequences_are_independent_per_subtopic(
    builder: message_builder.MessageBuilder,
) -> None:
    builder.build_order(WAYPOINT_NODES)
    instant = builder.build_instant_actions([{"actionType": "startPause"}])
    assert instant["headerId"] == 0


def test_new_order_starts_at_order_update_id_zero(
    builder: message_builder.MessageBuilder,
) -> None:
    message = builder.build_order(WAYPOINT_NODES)
    assert message["orderUpdateId"] == 0


def test_order_update_increments_order_update_id(
    builder: message_builder.MessageBuilder,
) -> None:
    first = builder.build_order(WAYPOINT_NODES)
    update = builder.build_order(WAYPOINT_NODES, order_id=first["orderId"])
    assert update["orderId"] == first["orderId"]
    assert update["orderUpdateId"] == 1


def test_explicit_stale_order_update_id_override_for_t07(
    builder: message_builder.MessageBuilder,
) -> None:
    first = builder.build_order(WAYPOINT_NODES)
    builder.build_order(WAYPOINT_NODES, order_id=first["orderId"])
    stale = builder.build_order(
        WAYPOINT_NODES, order_id=first["orderId"], order_update_id=0
    )
    assert stale["orderUpdateId"] == 0


def test_last_update_id_is_queryable(builder: message_builder.MessageBuilder) -> None:
    first = builder.build_order(WAYPOINT_NODES)
    builder.build_order(WAYPOINT_NODES, order_id=first["orderId"])
    assert builder.orders.last_update_id(first["orderId"]) == 1


def test_single_node_order_with_empty_edges_is_valid(
    builder: message_builder.MessageBuilder,
) -> None:
    message = builder.build_order([WAYPOINT_NODES[0]])
    assert message["edges"] == []
    validator = schema_loader.make_validator("order")
    assert list(validator.iter_errors(message)) == []


def test_malformed_scenario_node_raises_validation_error(
    builder: message_builder.MessageBuilder,
) -> None:
    bad_node = {"nodeId": "A", "sequenceId": 0}  # missing released + actions
    with pytest.raises(message_builder.MessageValidationError):
        builder.build_order([bad_node])


def test_build_instant_actions_is_schema_valid(
    builder: message_builder.MessageBuilder,
) -> None:
    message = builder.build_instant_actions(
        [{"actionType": "startPause"}, {"actionType": "cancelOrder"}]
    )
    validator = schema_loader.make_validator("instantActions")
    assert list(validator.iter_errors(message)) == []


def test_instant_actions_fill_action_id_and_blocking_type(
    builder: message_builder.MessageBuilder,
) -> None:
    message = builder.build_instant_actions([{"actionType": "startPause"}])
    action = message["actions"][0]
    assert action["actionId"]
    assert action["blockingType"] == message_builder.INSTANT_ACTION_BLOCKING_TYPE
