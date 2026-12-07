# Durable transfer kernel-lock standard

Use the operating system's advisory lock rather than a custom JSON/SQLite lease runtime.

## Required worker pattern

```bash
exec 9>"$PROJECT_ROOT/00_project/transfer.lock"
flock -n 9 || { echo "another transfer worker holds the project lock" >&2; exit 75; }
# Keep FD 9 open for the complete worker lifetime.
```

## Rules

- The lock is held by the actual long-lived worker, not a launcher wrapper.
- One project transfer lock permits one mutating transfer worker. Read-only verification may run separately.
- Do not infer progress from lock ownership. Require measured file/log byte growth over a stated interval.
- On worker exit the kernel releases the lock automatically; stale lock files are harmless.
- Never delete partial data merely because a lock is free. Inventory and integrity evidence still govern cleanup.
- Record source fingerprint, destination, worker PID/job, start time and expected inventory in the run record; these are provenance, not lock authority.
