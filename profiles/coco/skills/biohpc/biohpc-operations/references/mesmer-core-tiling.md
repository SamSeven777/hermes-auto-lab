# Xenium Mesmer full-core tiling: validated implementation notes

## Trigger
Use when a validated Mesmer crop must scale to an approved TMA core or other large Xenium ROI that cannot safely be inferred as one image.

## Tested architecture
1. Preserve approved half-open core rectangles and preflight exactly 18 unique cores before planning.
3. Use the maintained Xenium-analysis runtime (modern `tifffile`/`zarr`) for OME-TIFF crop extraction and per-core normalization; pass portable float32 YXC inputs to the pinned legacy Mesmer container.
4. Initialize `Mesmer()` once per core job, then process all prepared tiles sequentially. This avoids repeated model loading and Blackwell PTX compilation.
5. **Pad every edge tile to the exact nominal 1024×1024×2 input shape before Mesmer inference**, then crop the prediction back to the original tile extent before saving. Legacy DeepCell Mesmer can fail after physical-MPP rescaling when an edge tile has a nonstandard shape (observed model error: expected 256×256×2, found 560×256×2).
6. Stitch whole-cell and nuclear labels separately with overlap-based label unioning, while assigning final pixels only from each tile's non-overlapping core window.
7. Stage per-core inputs, tile labels, and stitched labels; atomically promote only after tile-count, nonempty artifact, shape, dtype, and success-marker checks pass.

## Pilot technical result
- Region_1/Core_1: 399 tile inputs; GPU inference and CPU stitching both completed.
- Stitched label shape: 18,122 × 16,625 × 2 (`int32`).
- Whole-cell labels: 65,698; nuclear labels: 59,663.
- Treat these as technical output counts only until native-Xenium comparison, seam QC, boundary QC, and biological assessment are complete.

## Pitfalls
- Do not submit thousands of independent tile jobs without a tested stitching stage: this produces fragmented cell masks and repeated cell counts.
- Do not pass small edge tiles directly to the legacy model; fixed-size padding is required.
- Per-crop min/max normalization is acceptable only for smoke tests. Production tiles require one robust scale per core (or another explicitly declared global normalization strategy) so seams are not driven by intensity scaling differences.
- A completed tile-inference job is not a completed core: require all expected tile files, stitching, reopened stitched array, and metadata/success markers.
- Do not rely blindly on a parent-array `afterok` dependency for downstream arrays. Verify every upstream array index was actually instantiated and completed; if only a subset runs, submit missing indices explicitly, then submit stitching only after all expected tile-inference `_SUCCESS` markers exist.
- If TensorFlow fails during GPU initialization with `uncorrectable ECC error encountered`, preserve successful outputs, retry only the failed core indices, and exclude the faulting compute node(s). This is a node/GPU fault, not a segmentation-parameter failure.
