# Bugs Index

Follow the bug-discovery protocol in `AGENTS.md` → "Required bug reporting" before creating a new
entry: search existing files first, use the next unused numeric ID, create from `TEMPLATE.md`, and
add a row here in the same operation.

## Open / Tracked

| ID | Title | Status | Related test case |
| --- | --- | --- | --- |
| BUG-001 | slide deck cannot scroll | Confirmed | N/A - presentation artifact |
| BUG-002 | ros2_to_vda5050 node crashes with TypeError when logging invalid MQTT messages | Confirmed | T02/T03/T04 (adapter-side publisher) |
| BUG-003 | blocked-path errorType mismatch between ros2_to_vda5050 and mission_runner | Resolved | T06 (`SAF-001`) |
| BUG-004 | Gazebo Compose startup fails before robot can be driven | Resolved | T05/T06 live mission tier |
