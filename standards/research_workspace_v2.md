# Research workspace standard v2

**Status:** active for new projects  
**Effective:** 2026-07-30  
**Owner:** Ram

## Why this replaces the earlier pattern

The prior role-numbered layout made outputs easy to browse and supported strong versioned provenance, but it mixed lifecycle stages and lacked a durable control plane. In the completed spatial project, the surviving root contained code/results/figures/reports/handoffs but no root README, AGENTS rules, project manifest, input registry, status/decision log, or release index. Large checkpoints accumulated inside analysis folders, active and superseded artifacts were inferred from names/reports, scheduler logs lived beside result tables, and some scripts embedded one BioHPC root.

V2 keeps the useful separation of workflows, results, figures, reports, and handoffs while adding project identity, immutable run records, explicit active/superseded status, and curated releases.

## Architecture

### 1. Global layer

- `/srv/README.md`: storage map and safety rules.
- `/srv/shared/project_registry.yaml`: project identity, root, and lifecycle status.
- `/srv/shared/project_state.md`: concise cross-project/infrastructure milestones only.
- `/srv/shared/server_log.md`: infrastructure changes.
- `/srv/shared/standards/`: reusable contracts/templates.

### 2. Project control plane (`00_project`)

`PROJECT.yaml`, `STATUS.md`, `DECISIONS.md`, and `ARTIFACTS.tsv` define what the project is, what is active, why decisions changed, and who owns the next action. The registry and project manifest must agree before work starts. Required lifecycle metadata include project ID, status, owner, canonical root, active release, data classification, retention date/decision, last verification time, and state-transition ID.

### 3. Inputs and compute

- `01_inputs`: manifests/pointers only. Declare immutable source path, checksum or source version, sample IDs, coordinate units, segmentation, panel/schema, and access constraints.
- `02_workflows`: code/config/environment/tests. Analysis-specific code may be owned by Dada; shared/production/HPC engineering is owned by Coco. Production workflows retain a source revision/file hash plus an exported environment lock, package inventory, or container digest sufficient for replay.
- `03_runs`: one immutable directory per run ID with command/config, job ID, logs, source/environment identity, inputs, outputs, validation, warnings, and resource usage. A failed run remains a run record but never becomes a canonical result. Mounted compute paths are execution mirrors, not canonical provenance; record project-relative logical paths and a verified path map.

### 4. Results and communication

- `04_results`: validated machine-readable results and justified checkpoints.
- `05_figures`: visualization artifacts with source-result mapping.
- `06_reports`: narrative interpretation; every quantitative claim traces to a table/result.
- `07_handoffs`: role transfers, not a substitute for status or provenance.
- `08_release`: compact curated releases with checksums, active cohort/methods, report, figures, tables, and reproducibility entry point.
- `99_archive`: index/stubs only until a PI-approved archive operation occurs.

## Artifact state model

Every material artifact is registered as one of:

- `candidate`: produced and validated technically, awaiting review/decision;
- `active`: authoritative for current work;
- `superseded`: preserved for provenance but replaced by a named artifact;
- `failed`: incomplete/invalid and never an input unless explicitly rehabilitated;
- `released`: included in a checksummed release.

Filenames alone do not establish state. Avoid `final2`, `new`, and ambiguous `latest`; use an explicit semantic version/run ID and the artifact registry.

## Large-file discipline

A large checkpoint must have a declared purpose, parent, status, checksum, and retention rationale. Prefer tables/deltas/replayable transforms to complete object copies for minor review steps. Do not duplicate raw data into projects. Use links/manifests for remote or mounted datasets. Inspect capacity and expected output size before writing.

## Handoff contract

A handoff names owner/sender/recipient, decision context, immutable inputs, exact commands/config, outputs and artifact status, validation, limitations, required decision, and next owner. Each handoff also has lifecycle status (`open`, `accepted`, `rejected`, `superseded`, or `closed`), recipient acknowledgement, and predecessor/successor links. Handoffs go to `07_handoffs/outbox/`; the recipient acknowledges or creates the next work artifact. Use `HANDOFF_TEMPLATE.md`.

## Completion gates

### Task
1. Declared artifact exists.
2. Validation/test/visual review appropriate to the artifact is recorded.
3. Inputs, commands/config, environment, and outputs are traceable.
4. Artifact state is registered.
5. Limitations and next owner are explicit.

### Project release
1. Active cohort/input/method decisions are frozen and registered.
2. Final report links and numeric claims resolve to active tables/figures.
3. Release contents have checksums, source/environment identity, and a reproducibility entry point.
4. `08_release/CURRENT.json` atomically names the single approved report, figures, tables, inputs, workflow revision, checksum manifest, and release handoff.
5. Superseded and failed artifacts are excluded from the release but remain traceable.
6. Retention/archive decision is recorded; archival movement requires PI approval.

## Migration rules

- Migration is additive first: add control files, manifests, and registries.
- Do not move/delete/duplicate existing data merely to match the new tree.
- Register legacy locations and active pointers.
- Measure duplicate/obsolete storage and propose an archive/deletion plan with checksums and rollback scope.
- Execute moves/deletion only after PI approval, then verify source/destination and update registries/state.

## Advantages

- Faster onboarding and artifact discovery.
- Cleaner role boundaries without forcing serial work.
- Reproducible run records separated from scientific results.
- Explicit active/superseded lifecycle and compact releases.
- Lower checkpoint duplication and safer storage management.
- Retired projects cannot be accidentally reopened by hardcoded agent paths.

## Caveats

- More metadata is required at project start and per run.
- Existing projects remain mixed-layout until individually migrated.
- Manifests and registries become failure points if not validated and updated.
- Links/pointers can break when mounts change; record source identity/checksum and verify at use.
- Storage savings require a later PI-approved retention decision; documentation alone does not remove duplicates.
- The lifecycle directory list is a placement contract, not a requirement to pre-create empty folders. After the PI removes unused empty directories, do not recreate them until an approved task has a concrete output for that location; mandatory control files remain required before project execution.

## Science-first operational reform — 2026-08-18

- Follow `/srv/shared/standards/OPERATIONAL_REFORM_20260815.md` and `/srv/shared/lab_architecture_v2.md`.
- Use `/srv/shared/standards/SCIENCE_FIRST_WORK_PACKET.md`; amend an existing WP unless question, owner or canonical deliverable changes.
- Validation follows `/srv/shared/standards/SCIENCE_FIRST_VALIDATION_TIERS.md` and claim risk.
- Register one decision-bearing candidate bundle; component detail stays in its manifest/run record.
- Handoffs occur on ownership transfer, not same-owner correction.
- Use one semantic preflight, one final visual review and at most two correction cycles.
- Keep CURRENT_FILES at no more than 20 lines and STATUS near 12 lines; failed/superseded history is audit-only.
- Durable transfers retain worker-held kernel `flock`; custom Agent System v2/v2.1 remains rejected.
