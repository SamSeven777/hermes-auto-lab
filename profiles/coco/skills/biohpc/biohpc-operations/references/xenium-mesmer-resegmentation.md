# Xenium multichannel Mesmer resegmentation

Use this reference when retiring a failed transcript-first/Cellpose workflow and replacing it with image-first DeepCell Mesmer segmentation on Xenium morphology data.

## Input discovery and schema validation

- Treat raw Xenium data as immutable.
- Inspect both `morphology.ome.tif` and `morphology_focus/*.ome.tif`; do not infer array semantics from filenames.
- A Xenium run may expose `morphology.ome.tif` as a DAPI `ZYX` stack while each channel-named morphology-focus file exposes the same multichannel `CYX` OME series. Read OME channel names, axes, shapes, pyramid levels, dtype, and physical pixel size before choosing a source.
- Check whether channel-named files are byte-identical, hard-linked, or logically equivalent. If equivalent, select one canonical four-channel source rather than reading redundant copies.
- Cross-check OME physical pixel size against `experiment.xenium` independently for every region.
- Expected multi-tissue stains may include DAPI, ATP1A1/CD45/E-Cadherin, 18S, and alphaSMA/Vimentin, but channel presence/order must come from metadata rather than assumptions.

## Mesmer image construction

- Nuclear input: DAPI.
- Whole-cell input: build from separately normalized cell channels. Estimate robust percentiles per channel from deterministic stratified tissue tiles, scale each channel to `[0,1]`, and combine only after normalization.
- Benchmark explicit candidates rather than allowing the brightest channel to dominate:
  1. membrane-only;
  2. membrane plus 18S;
  3. membrane, 18S, and alphaSMA/Vimentin.
- Preserve configuration and normalization estimates by region.
- Report lineage/compartment sensitivity: epithelial, immune, stromal, low-signal/necrotic, dense, and large-cell fields can behave differently.

## Runtime gate

DeepCell/TensorFlow GPU compatibility is a high-risk dependency. Prefer a pinned Apptainer image when available; otherwise create a dedicated conda prefix on a BioHPC compute node. Do not reuse Cellpose/Baysor environments. Require all of the following before pipeline development or full submission:

1. Mesmer import succeeds.
2. TensorFlow detects the requested GPU.
3. A synthetic tile inference succeeds.
4. A real Xenium 256–512 px tile inference succeeds.
5. Output labels have expected dimensions and integer dtype.
6. Runtime, CUDA, GPU, executable, package versions, and image/environment checksum are recorded.

Import success alone is not validation.

## Pipeline architecture

1. Validate manifests, channels, coordinates, and input checksums.
2. Read pyramid/chunked OME data; never materialize a whole ~100k-pixel-scale image in memory.
3. Run Mesmer on overlapping tiles with half-open tile/core windows and restartable per-tile success markers.
4. Stitch deterministically using overlap IoU/overlap fractions plus union-find global relabeling; test seam and corner cases.
5. Compare whole-cell labels with Mesmer/native Xenium nuclei. Merge only obvious fragments that substantially overlap the same nucleus and meet geometric criteria. Log every merge and preserve the pre-reconciliation mask.
6. Do not automatically split multi-nuclear cells; hepatocytes may be multinucleated. Report zero-, one-, and multi-nucleus fractions.
7. Export chunked labels, cell polygons, cell metadata, and validated pixel-to-micron coordinates.
8. Stream `transcripts.parquet` in bounded-memory batches, preserve transcript IDs/unassigned molecules, and construct sparse cell-by-gene counts. Never default to a dense pandas matrix.
9. Write H5AD with explicit `obs`/`var` contracts and reopen in backed mode to validate dimensions, uniqueness, sparsity, and layers.
10. Stage all outputs under `.staging/<run_id>` and atomically promote only after technical validation.

## Crop gate and QC

Before full regions, run representative deterministic crops end-to-end through labels, polygons, transcript assignment, sparse matrix/H5AD, provenance, and `_SUCCESS`. Compare channel composites using technical metrics: seam rate, cell area, segments per nucleus, zero/one/multiple-nucleus fractions, transcript assignment, and boundary-to-signal agreement.

For this lab, produce individual candidate panels only—one crop per file. Do not make contact sheets, duplicate overviews, or upscaled/native-resolution zooms unless explicitly requested.

## Safe retirement of a failed workflow

When the PI requests removal of prior processes, code, environments, and analyses:

- Recheck `squeue`, `sacct`, and user processes immediately before cleanup.
- Build a machine-readable explicit allow-list manifest; include path, category, size, mtime, and existence. Hash small scripts/configs before deletion.
- Unit-test protected paths. Reject `/`, `/work`, project roots, unresolved symlinks, and every path under `raw/`.
- Never use wildcard deletion such as `rm -rf *cellpose*`.
- Run large cleanup on a BioHPC compute node, not through CIFS.
- Verify every allowed path is absent and every protected raw/unrelated root remains present; record reclaimed space and failures.
- Keep shared project-state history append-only even when obsolete workflow artifacts are removed.

## Production validation

Require agreement among SLURM state, logs, validation reports, and `_SUCCESS`. Check nonempty artifacts; consistent label/polygon/metadata/matrix IDs; transcript accounting; coordinate bounds; no duplicate IDs; sparse matrix dimensions; backed H5AD reopen; and meaningful DAPI/whole-cell/boundary signal in sampled QC panels. Include the lab's standard SLURM email directives.