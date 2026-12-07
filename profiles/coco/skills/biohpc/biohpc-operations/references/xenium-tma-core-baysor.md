# Xenium TMA core-level Baysor execution

## When to use
Use when a nominal Xenium Region contains physically separated TMA cores and whole-region Baysor exceeds practical single-node limits or fails in large-data stages. Treat each core as an independent spatial unit only after visual approval of its ROI.

## Source-first policy for third-party tools
- Preserve upstream source and installed binaries. Before considering source edits, check official issues/releases and use input/configuration, resources, or workflow partitioning.
- Do not make a local third-party source patch the default remedy. Obtain explicit user approval before any experimental source modification; use a disposable branch/build and never overwrite the official runtime.
- If a failed experiment is removed, correct provenance records so they do not imply the removed build produced canonical results.

## Core-level workflow
1. Reuse existing global Cellpose boundary output; do **not** rerun Cellpose per core by default.
2. Produce read-only QC artifacts before any split:
   - whole-Region DAPI + Cellpose boundary overlay;
   - native-resolution per-core zooms where boundaries are visually resolvable;
   - a `review_required` rectangle manifest, including pixel and micron bounds.
3. Require PI review/approval of all candidate core boxes. Rectangles may enclose circular cores; add a documented margin that cannot bridge cores.
4. Assign Cellpose objects to exactly one core by polygon centroid, retaining global micron coordinates. Validate every object is assigned once; create a per-core prior Parquet only after approval.
5. Filter transcripts to each approved core rectangle and run one staging-only Baysor task per core. Prefix all output cell IDs with Region/Core before merging.
6. Validate transcript coverage and uniqueness across the core union, Cellpose prior coverage, output schema, cell/polygon correspondence, and no overlap/gaps at core boundaries. Recompute downstream cluster labels across cores if cross-core comparability is required: per-core Louvain cluster IDs are local labels.
7. Benchmark on a successfully completed Region first (e.g., compare corewise results with its whole-Region run) before processing failed Regions.

## Important distinction
`vector::_M_default_append` with SLURM `FAILED`/exit 1 is an application-level C++ vector allocation/length failure, not proof of a scheduler-recognized OOM event. Verify `sacct` reason/exit code and kernel/cgroup evidence before calling a failure memory exhaustion.

## Useful external evidence (checked 2026-07)
- Baysor issue #87: large data memory scales badly; manual partitioning was the available workaround at the time.
- Baysor issue #152: maintainer points users with large-run memory issues to Sopa.
- Baysor issue #180: maintainer recommends C++ Baysor for high-memory Xenium; a current C++ release may still require core/patch partitioning at larger scale.
- Current Sopa documentation provides overlapping transcript patches and `sopa resolve baysor` conflict resolution. Its Xenium prior example uses 1000-µm patches with 20-µm overlap. Smoke-test Sopa compatibility with the selected Baysor executable and prior format before a production run.
