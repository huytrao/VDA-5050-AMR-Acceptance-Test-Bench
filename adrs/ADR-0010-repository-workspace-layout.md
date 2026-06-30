# ADR-0010: Repository & Workspace Layout

## Status

Accepted

## Context

`robot_adapter` and `simulation` are ROS 2 packages that need a colcon workspace to build.
`test_controller` and `cloud` are plain Python, with no ROS 2 dependency at all. Nothing
previously specified how these two worlds coexist in one repository — the folders existed flat
at the repo root with no `package.xml`, no `pyproject.toml`, and no workspace root, so nothing
could actually be built.

## Decision

- `ros2_ws/src/` contains the ROS 2 (`ament_python`) packages: `robot_adapter`, `simulation`.
- `test_controller/` and `cloud/` remain plain Python packages at the repo root, each with its own
  `pyproject.toml`, installable independently of the ROS 2 workspace.
- Each repo-root Python package groups its own subpackages — `order_sender` + `scenario_runner`
  under `test_controller`; `telemetry_ingestor` + `report_generator` + `gate_evaluator` under
  `cloud` — rather than being split into four separately-versioned installable packages, since
  each group is developed and released together.
- `ros2_ws/` is only a colcon workspace root, not a package itself. Nothing outside `ros2_ws/`
  depends on ROS 2.

## Rationale

- Keeps colcon's build graph scoped to only the packages that actually need it; `test_controller`
  and `cloud` can be developed, tested, and deployed (e.g. `cloud` as a set of Cloud Functions or
  containers) without any ROS 2 toolchain installed.
- Matches how most mixed ROS 2 / non-ROS 2 monorepos are structured in practice, which keeps this
  project legible to anyone who already knows ROS 2 tooling.

## Alternatives considered

- **Whole repo as one colcon workspace** — rejected: forces non-ROS 2 components through ROS 2
  build tooling for no functional benefit.
- **Separate repos or git submodules per component** — rejected: adds cross-repo versioning
  overhead disproportionate to this project's size.

## Consequences

- `colcon build` must be run from `ros2_ws/`, not the repo root.
- A future CI pipeline needs two build steps: `colcon build` for `ros2_ws/`, plus `pip install -e`
  for `test_controller/` and `cloud/`.
- `AGENTS.md` → Source Code Structure and `README.md` → Repository layout reflect the
  `ros2_ws/src/...` paths as of this ADR.
