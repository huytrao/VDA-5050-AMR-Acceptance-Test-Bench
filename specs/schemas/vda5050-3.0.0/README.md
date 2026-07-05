# VDA 5050 3.0.0 — Vendored Official Schemas

These JSON Schema files are vendored verbatim from the official VDA 5050 standard repository
(`https://github.com/VDA5050/VDA5050`, tag `3.0.0`, `json_schemas/`), MIT-licensed (see
`LICENSE.txt` in this folder). They are the **normative** source for message validation — the
prose in [../vda5050-protocol-reference.md](../vda5050-protocol-reference.md) is a convenience
summary only and defers to these files on any disagreement.

| File | VDA 5050 message |
| --- | --- |
| `order.schema.json` | Order |
| `state.schema.json` | State |
| `connection.schema.json` | Connection |
| `factsheet.schema.json` | Factsheet |
| `instantActions.schema.json` | InstantActions |
| `visualization.schema.json` | Visualization |
| `zoneSet.schema.json` | ZoneSet (optional, reserved — see protocol reference) |
| `responses.schema.json` | Responses (optional, reserved — see protocol reference) |

## Known upstream defect: trailing commas

`order.schema.json`, `factsheet.schema.json`, and `visualization.schema.json` as published by VDA
contain trailing commas (e.g. after the last property in an object) that make them **invalid
strict JSON** — `json.load()` / `JSON.parse()` will raise a syntax error on them as-is.
`connection.schema.json`, `state.schema.json`, `instantActions.schema.json`, `responses.schema.json`,
and `zoneSet.schema.json` are strict-JSON-valid.

This is an upstream authoring defect, not introduced by vendoring. **Do not hand-edit these files
to fix it** — that would mean silently maintaining a fork of the normative source with no upstream
diff trail. Instead, any code that loads these three files must either:

- strip trailing commas before parsing (e.g. a small `json5`-tolerant loader), or
- use a JSON5/JSONC-tolerant schema loader library.

Whichever approach is chosen belongs in the relevant `test_controller`/`cloud` component's
implementation, not here — this note exists so the next implementer doesn't lose time
rediscovering it. Track upgrading past this (e.g. re-vendoring from a later patch tag if VDA fixes
it) as a backlog item once one exists.

## Known upstream defect: `typeSpecification.required` field name mismatch

`factsheet.schema.json`'s `typeSpecification.required` array names a field `mobileRobotKinematic`
(singular), but `typeSpecification.properties` only defines `mobileRobotKinematics` (plural). A
factsheet that only sets the documented `mobileRobotKinematics` property fails schema validation
on the misspelled `required` entry unless it also sets a literal `mobileRobotKinematic` key. This
was discovered while implementing T04 (`test_controller/scenario_runner/factsheet_validator.py`,
VDA-006/VDA-010) test fixtures. Per the same rule as the trailing-comma defect above, do not
hand-edit the vendored file — any code/tests building a Factsheet message should set both keys
until this is fixed upstream (or a later vendored tag corrects it).

## Updating

To pull a newer schema revision: replace these files from the corresponding tag in
`https://github.com/VDA5050/VDA5050/tree/<tag>/json_schemas`, update the version in
`specs/vda5050-spec.md` §1 and this folder's path (`vda5050-<version>`), and re-check for this same
trailing-comma issue (it may be fixed in a later tag).
