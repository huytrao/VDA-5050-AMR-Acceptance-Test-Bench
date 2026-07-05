# robot_adapter Release Process (PB-008)

ADR-0008 defines `SoftwareVersion` as the `robot_adapter` Docker image tag, but left "a container
build/publish step" explicitly out of scope, "tracked as a backlog item" — this document and the
paired `.github/workflows/robot-adapter-image.yml` are that backlog item.

## Build and tag convention

- Image name: `ghcr.io/<org>/vda5050-robot-adapter` (GitHub Container Registry — no separate
  registry account/secret needed beyond the repository's own `GITHUB_TOKEN`; swap for another
  registry by editing the workflow's `env.REGISTRY` if preferred later).
- Tag: exactly the `SoftwareVersion` string (e.g. `v0.8.4`), taken from the git tag that triggered
  the build (see below). `latest` is also pushed for convenience but must never be what a real
  acceptance run references — a run's `SoftwareVersion` must always be a specific, immutable tag
  (ADR-0008: the release ledger records one exact version per run).
- Build context: the repository root, `-f ros2_ws/src/robot_adapter/Dockerfile` (the Dockerfile
  only `COPY`s `ros2_ws/src/robot_adapter/`, so `simulation` and `test_controller` are never part
  of the image, matching ADR-0008's "only robot_adapter is versioned" decision).

## Local build/publish (manual, until CI is trusted)

```sh
docker build -f ros2_ws/src/robot_adapter/Dockerfile -t ghcr.io/<org>/vda5050-robot-adapter:v0.8.4 .
docker push ghcr.io/<org>/vda5050-robot-adapter:v0.8.4
```

## CI build/publish

`.github/workflows/robot-adapter-image.yml` builds and pushes on every git tag matching
`robot_adapter-v*` (e.g. `robot_adapter-v0.8.4` pushes `ghcr.io/<org>/vda5050-robot-adapter:v0.8.4`),
plus a manual `workflow_dispatch` trigger for ad hoc builds. It does not run on every push to
`main` — a release ledger row (ADR-0008) should only ever point at a deliberately tagged version,
not an arbitrary commit.

## Known limitations

- **Not exercised in CI yet** — this workflow has not been run by an actual GitHub Actions job as
  part of this task (would need a real push/tag event and repository secrets this sandbox doesn't
  have). The Dockerfile it builds *was* validated locally in this session with a real `docker
  build` (Docker Desktop is available here — see VDA-012's findings); see `AGENT_CHANGELOG.md` for
  the exact result.
- No automated version bump/tagging step — cutting a release still means a human runs
  `git tag robot_adapter-vX.Y.Z && git push --tags`.
- The image's `ENTRYPOINT`/`CMD` currently default to an interactive shell rather than launching a
  real node, since no `console_script` is registered yet in `robot_adapter/setup.py` (pending
  VDA-002/VDA-005). Update both together once those land.
