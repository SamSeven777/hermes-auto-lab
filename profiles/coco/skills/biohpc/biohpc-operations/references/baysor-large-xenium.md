# Large Xenium / Baysor troubleshooting and decomposition

## Triage before changing source

1. Read the exact application phase and exception; query `sacct`/`squeue` for `State`, `Reason`, `ExitCode`, and memory accounting.
2. Search the upstream repository's open and closed issues, releases, current branch head, and maintainer comments before proposing a local patch.
3. Try supported configuration/resource/workflow controls first. For Baysor, distinguish:
   - confidence/noise estimation failures;
   - segmentation initialization/iteration failures;
   - NCV/local-color failures.
   Flags that skip local colors do not solve an earlier confidence/noise failure.
4. Prefer natural experimental decomposition (FOV, TMA core, ROI) before arbitrary tiles.
5. Modify third-party source only after explicit user approval and only with a red-capable regression test plus a full-scale validation. A crop passing does not prove a full-scale memory failure is fixed.

## Do not overdiagnose OOM

`vector::_M_default_append` plus `FAILED`, `Reason=None`, and `ExitCode=1:0` is not proof of a scheduler OOM. It can be a C++ vector length/capacity/allocation failure. Call it confirmed OOM only when there is evidence such as `OUT_OF_MEMORY`, cgroup/kernel OOM messages, signal 9/exit 137, or trustworthy peak-memory accounting.

## Relevant upstream guidance (checked 2026-07)

- Baysor issue [#87](https://github.com/kharchenkolab/Baysor/issues/87): maintainers acknowledged scaling problems for very large datasets; the then-supported workaround was manual splitting by FOV.
- Issue [#152](https://github.com/kharchenkolab/Baysor/issues/152): maintainer pointed users with large-data memory failures to Sopa.
- Issue [#175](https://github.com/kharchenkolab/Baysor/issues/175): large Xenium failure during noise estimation; no parameter-level resolution was posted.
- Issue [#180](https://github.com/kharchenkolab/Baysor/issues/180): maintainers recommended the C++ branch for reduced memory, but this does not guarantee that every larger-than-300M-transcript confidence run fits.
- There was no exact upstream report for `vector::_M_default_append` in C++ confidence estimation at the time checked.

## TMA-core strategy

When a Xenium Region contains spatially disconnected TMA cores, treat each core as the natural independent FOV:

1. Build and review a core manifest (`region`, `core_id`, coordinate bounds/ROI, transcript count, prior-object count).
2. **Preflight the complete manifest before writing any canonical per-core output:** require exactly the expected core IDs per Region, valid positive-area boxes, and pairwise non-overlap. Candidate rectangles marked `review_required` are not automatically a valid partition. Stop on an overlap; do not silently clip, shrink, or assign the overlap to one core without explicit approval of a revised boundary rule.
3. Assign every Cellpose/prior polygon to exactly one core by centroid/ROI and emit an explicit per-core prior. Reject a centroid-assigned polygon when any of its vertices lies outside that core's box; this catches boundary clipping despite centroid assignment.
4. Add a small spatial margin that cannot reach a neighboring core; verify no polygon is clipped.
5. Run one restartable SLURM task per core, with staging and atomic promotion. If preparation fails after any output is written, remove incomplete per-core output rather than leaving a partial canonical prior set.
6. Prefix cell IDs globally (`R{region}_C{core}_...`) before merging.
7. Assert that retained transcript IDs are unique across cores and their union equals the configuration-filtered input inside all core ROIs.
8. Treat Baysor cluster numbers as run-local; do not compare cluster integers across independently segmented cores as biological labels.
9. If a full Region completed, use it as a benchmark: compare each core's transcript coverage, cell count, area/transcript distributions, and edge behavior before scaling to failed Regions.

This is preferable to arbitrary grid tiling because disconnected cores have no biological cell spanning the gap and do not require seam conflict resolution.

## Sopa when natural FOV splitting is unavailable

Current Sopa supports overlapping transcript patches, per-patch Baysor execution, and conflict resolution (`sopa resolve baysor`). Its Xenium prior example uses 1000-µm patches with 20-µm overlap, but these are starting values, not universal defaults. Validate C++ Baysor compatibility (version detection, polygon JSON, count-matrix format, prior labels) on a bounded fixture before full submission. Sopa can use existing Cellpose boundaries via `prior_shapes_key` after conversion to SpatialData shapes.

## Technical output validation

- Required outputs and `_SUCCESS` must be non-empty and agree with scheduler completion.
- Compare `segmentation.csv` rows to the **configuration-retained** input count, not raw Parquet rows; account for excluded controls and `min_molecules_per_gene`.
- Cell-stat row count should match polygon object count.
- Count matrix must be non-empty with expected genes/cells.
- Validate JSON parseability, transcript-ID uniqueness/coverage, and no cross-core duplicates.

## Provenance pitfall

Never query a mutable source checkout at job end to populate the run manifest. Capture the commit and binary checksum once at job start, store them in immutable shell variables, and write those captured values at promotion time. Otherwise a checkout changed during a long run can produce a false manifest even when the binary was unchanged.
