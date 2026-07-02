# GitFlow Quick Reference

See [ADR-0004](../adrs/ADR-0004-gitflow-and-branching.md) for the decision record.

## Branches

- `main` — always stable, always demoable
- `feature/<task-id>-short-name` — all task work (e.g. `feature/VDA-003-connection-loss-scenario`)
- `hotfix/*` — urgent fixes to `main` only
- `release/*` — release stabilization only, when needed

## Commits

```txt
<task-id>: <short description>
```

Examples:

```txt
VDA-001: implement order_sender MQTT publisher
VDA-003: add connection-loss recovery scenario
VDA-007: fix stale orderUpdateId not rejected
```

## PR flow

1. Branch from latest `main`
2. Implement, keep the diff small and reviewable
3. Open PR, link the task ID
4. Update the task file and sprint file to `Review`
5. On merge, update the task file to `Done`
