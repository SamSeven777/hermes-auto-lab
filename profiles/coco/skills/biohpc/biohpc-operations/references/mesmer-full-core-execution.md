# Mesmer full-core execution: validated pattern

## Scope and outcome

For Xenium TMA cores, a 1024-pixel crop smoke test was insufficient for whole-core execution. Approved core rectangles generated 6,913 overlapping 1024-pixel tiles across 18 cores. All core label-mask outputs were technically validated after tiled inference and stitching.

## Reliable pipeline

1. Derive a tile manifest from the approved core rectangles using half-open coordinates and retain core-window ownership coordinates.
2. Use a maintained Xenium Python runtime for OME-Zarr tile extraction and per-core robust normalization. Do not rely on a legacy inference container for modern multi-file OME-TIFF reads.
3. Keep one Mesmer model session alive per core; do not re-instantiate the model per tile.
4. Legacy DeepCell Mesmer requires fixed-size inputs. Pad undersized edge tiles to the nominal tile size before inference, then crop label outputs back to the original valid tile extent.
5. Stitch tile labels using overlap unions plus non-overlapping core-window ownership. Label arrays from valid tiles alone are not core segmentation results.
6. Stage all core inputs, inference labels, and stitched masks; promote only after expected tile counts, `_SUCCESS`, nonempty artifacts, and label checks pass.
7. Validate each stitched core: two label channels, int32, nonzero whole-cell/nuclear labels, summary counts equal array maxima, and reopenable files.
8. Only after a complete-core pilot passes, scale other cores. For transcript assignment, stream Parquet by batches; convert Xenium microns to morphology pixels using `experiment.xenium` pixel size, then subtract core offsets and use half-open label bounds.

## Scheduler and hardware recovery

- Do not assume `afterok:<array-parent>` is safe after a throttled array submission. Confirm all expected array task IDs were instantiated and completed before submitting a downstream stage.
- If GPU initialization reports an uncorrectable ECC error, treat it as node hardware failure. Preserve successful tasks, verify no canonical output was promoted for failed tasks, and resubmit only those array indices while excluding the affected nodes.

## Provenance notes

- Capture final container SHA-256, submitted script checksum, tile-manifest path/checksum, normalized channel ranges, and per-core task IDs at submission time.
- A full-core label-mask result is not yet a downstream-ready resegmentation product: polygon conversion, streamed transcript assignment, sparse matrix construction, and H5AD validation remain separate stages.
