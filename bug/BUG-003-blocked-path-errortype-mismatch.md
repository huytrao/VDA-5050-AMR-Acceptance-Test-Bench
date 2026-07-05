# BUG-003: blocked-path errorType mismatch between ros2_to_vda5050 and mission_runner

Status: `Resolved`

## Actual behavior

After merging all feature branches, the two sides of the T06 (`blocked_path_handling`) contract
disagreed on the VDA 5050 `errorType` string for a blocked path:

- `ros2_ws/src/robot_adapter/ros2_to_vda5050/constants.py` published
  `ERROR_TYPE_BLOCKED_PATH = "blocked_path"` (VDA-005).
- `test_controller/scenario_runner/mission_runner.py` judges T06 by looking for
  `BLOCKED_PATH_ERROR_TYPE = "obstacleBlockingPath"` (VDA-011).

With the mismatch, a robot that correctly reports a blocked path would still FAIL T06: the judge
never sees the errorType it expects.

## Expected behavior

One shared convention. VDA-011's task file and its `tasks/README.md` row explicitly state that
VDA-011 "defines the `BLOCKED_PATH_ERROR_TYPE` convention VDA-005 must adopt", and VDA 5050 has
no standard enum for this — so `"obstacleBlockingPath"` (camelCase, matching VDA 5050 field
style) is the canonical value and the adapter must publish it.

## Evidence

- `git grep` on merged main (2026-07-06): the two constants above held different values.
- Both branches were developed in parallel worktrees against the same base commit; neither could
  see the other's constant. Found during post-merge integration review; caught by no test because
  each side's tests used its own constant.

## Impact

- T06 (`blocked_path_handling`) / rule `SAF-001`: guaranteed false FAIL once run end to end.

## Related context

- Test case: `standards/vda5050_test_coverage.md` (T06)
- Rule: `standards/acceptance_criteria.yaml` (`SAF-001`)
- Task/PR: integration fix applied on `main` right after the VDA-001..013 merge train
  (2026-07-06); origin tasks `VDA-005`, `VDA-011`

## Validation

`ros2_to_vda5050/constants.py` changed to `ERROR_TYPE_BLOCKED_PATH = "obstacleBlockingPath"`
(adapter side adopts VDA-011's convention, per the recorded ownership). Full merged-main test
suites re-run afterwards: test_controller 102 passed, cloud 60 passed, robot_adapter 13 passed,
simulation 8 passed. Live end-to-end T06 remains pending the Gazebo runtime (PB-010/VDA-012).
