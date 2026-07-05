"""Static validation for the VDA-003 warehouse world assets.

These tests check file well-formedness and cross-file consistency (e.g. waypoint poses match
between config/waypoints.yaml and worlds/warehouse.world). They do not launch Gazebo or ROS 2 -
no GUI/GPU-backed simulation session was available to verify this in the environment this task
was implemented in (see the VDA-003 task file's Definition of Done for what remains to be
confirmed with a live Gazebo run).
"""

import ast
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

GAZEBO_WAREHOUSE = Path(__file__).resolve().parents[1] / "gazebo_warehouse"
SCENARIOS = Path(__file__).resolve().parents[1] / "scenarios"


def test_world_file_is_well_formed_xml() -> None:
    """warehouse.world must parse as valid XML/SDF."""
    ET.parse(GAZEBO_WAREHOUSE / "worlds" / "warehouse.world")


def test_obstacle_model_is_well_formed_xml() -> None:
    """The spawnable obstacle model's config and SDF must both parse."""
    model_dir = GAZEBO_WAREHOUSE / "models" / "blocking_obstacle"
    ET.parse(model_dir / "model.config")
    ET.parse(model_dir / "model.sdf")


def test_waypoints_yaml_is_valid_and_has_a_b_c() -> None:
    """config/waypoints.yaml must define exactly A, B, C with numeric x/y/yaw."""
    with open(GAZEBO_WAREHOUSE / "config" / "waypoints.yaml", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)

    assert set(data["waypoints"].keys()) == {"A", "B", "C"}
    for name, pose in data["waypoints"].items():
        assert {"x", "y", "yaw"} <= pose.keys(), f"waypoint {name} missing a pose field"
        assert isinstance(pose["x"], (int, float))
        assert isinstance(pose["y"], (int, float))
        assert isinstance(pose["yaw"], (int, float))


def test_waypoint_poses_match_world_markers() -> None:
    """Each waypoint_*_marker pose in the world file must match config/waypoints.yaml."""
    with open(GAZEBO_WAREHOUSE / "config" / "waypoints.yaml", encoding="utf-8") as handle:
        waypoints = yaml.safe_load(handle)["waypoints"]

    tree = ET.parse(GAZEBO_WAREHOUSE / "worlds" / "warehouse.world")
    marker_poses = {}
    for model in tree.getroot().iter("model"):
        name = model.get("name", "")
        if name.startswith("waypoint_") and name.endswith("_marker"):
            letter = name.removeprefix("waypoint_").removesuffix("_marker").upper()
            pose_text = model.find("pose").text.split()
            marker_poses[letter] = (float(pose_text[0]), float(pose_text[1]))

    assert set(marker_poses.keys()) == set(waypoints.keys())
    for letter, (world_x, world_y) in marker_poses.items():
        assert world_x == waypoints[letter]["x"], f"waypoint {letter} x mismatch"
        assert world_y == waypoints[letter]["y"], f"waypoint {letter} y mismatch"


def test_nav2_params_yaml_is_valid() -> None:
    """config/nav2_params.yaml must parse and declare the servers the launch file brings up."""
    with open(GAZEBO_WAREHOUSE / "config" / "nav2_params.yaml", encoding="utf-8") as handle:
        params = yaml.safe_load(handle)

    for server in ("amcl", "controller_server", "planner_server", "bt_navigator"):
        assert server in params, f"missing {server} section"


def test_map_yaml_references_an_existing_pgm_with_matching_dimensions() -> None:
    """maps/warehouse.yaml must point at a real PGM file consistent with its own header."""
    maps_dir = GAZEBO_WAREHOUSE / "maps"
    with open(maps_dir / "warehouse.yaml", encoding="utf-8") as handle:
        map_meta = yaml.safe_load(handle)

    pgm_path = maps_dir / map_meta["image"]
    assert pgm_path.is_file()

    with open(pgm_path, "rb") as handle:
        magic = handle.readline().strip()
        width, height = (int(token) for token in handle.readline().split())
        handle.readline()  # maxval
        pixel_data = handle.read()

    assert magic == b"P5"
    assert len(pixel_data) == width * height


def test_launch_file_is_syntactically_valid_python() -> None:
    """warehouse_bringup.launch.py must at least parse as Python."""
    launch_file = GAZEBO_WAREHOUSE / "launch" / "warehouse_bringup.launch.py"
    ast.parse(launch_file.read_text(encoding="utf-8"))


def test_scenario_yaml_files_reference_known_waypoints_and_obstacle() -> None:
    """normal_mission.yaml and blocked_path.yaml must only reference real waypoints/models."""
    with open(GAZEBO_WAREHOUSE / "config" / "waypoints.yaml", encoding="utf-8") as handle:
        known_waypoints = set(yaml.safe_load(handle)["waypoints"].keys())

    for scenario_file in ("normal_mission.yaml", "blocked_path.yaml"):
        with open(SCENARIOS / scenario_file, encoding="utf-8") as handle:
            scenario = yaml.safe_load(handle)

        route_waypoints = {step["waypoint"] for step in scenario["route"]}
        assert route_waypoints <= known_waypoints

        for obstacle in scenario.get("obstacles", []):
            assert obstacle["model"] == "blocking_obstacle"
            assert obstacle["spawn_after_waypoint"] in known_waypoints
