# Mesmer-first Xenium: container and crop-gate pattern

## When this applies

Use for Xenium morphology resegmentation when the segmentation model is containerized, but the model runtime is older than the image-reading stack or has model-weight access constraints.

## Proven pattern

1. **Validate the model constructor, not merely imports.** A container can import DeepCell/TensorFlow while failing during `Mesmer()` because weights are fetched lazily. Treat successful model construction plus GPU detection as the environment gate.
2. **Keep provenance JSON clean.** Model download libraries may write progress to stdout. Redirect their stdout to stderr while constructing/downloading the model, then emit JSON on stdout or write it directly. Hash the final promoted image path, not a staged path.
3. **Separate modern image I/O from legacy model inference.** If the model container lacks a compatible `zarr`/OME-TIFF reader or uses an old Python:
   - on a compute node, use a current validated Xenium analysis environment to extract a bounded CYX crop from OME-TIFF via `tifffile` + `zarr`;
   - atomically promote `crop_cyx.npy` and JSON metadata containing source, region, half-open crop bounds, shape, and dtype;
   - bind the crop cache into the model container and run inference only on the NPY data.
   This prevents dependency changes to an immutable inference image and makes input I/O separately testable.
4. **Crop gate before whole-region work.** Require: crop cache success marker; NPY non-empty and shape/channel validation; model output labels non-empty; summary/provenance parse; stage-to-final atomic promotion. Do not begin tiled full-region segmentation first.
5. **Blackwell/legacy TensorFlow warning.** Older TensorFlow containers may JIT/PTX compile for newer GPU architectures. Confirm device creation and model initialization in the log; a multi-minute first run can be expected. Do not call it hung without scheduler/application evidence.
6. **Compile and test against the actual container interpreter.** Legacy images can run Python versions that reject otherwise-valid modern syntax (for example postponed annotations, PEP 585 built-in generic annotations, or PEP 604 unions). Before submitting the first inference job, run `python -m py_compile` and the relevant unit tests under the image interpreter with the same bind mounts and `PYTHONPATH` planned for SLURM. Do not assume the workstation interpreter is a compatibility proxy.
7. **Freeze the submitted wrapper, not just the mutable checkout.** Record the submitted SLURM script SHA-256, resolved container checksum, source-script checksums, cache/input metadata checksum, and exact command at job start. A later editable code tree is not reliable provenance for a completed crop.
8. **Do not scale an unstiched crop workflow to complete TMA cores.** First generate a tile manifest directly from the approved half-open core rectangles and count the workload. A 1024-pixel/128-pixel-overlap plan can produce thousands of tiles across 18 cores. Implement and unit-test overlap merging before submission: namespace labels by tile, union labels sharing nonzero overlap, retain pixels only from nonoverlapping ownership cores, then validate no coverage gaps or duplicate ownership. A representative crop is a smoke test, not a full-core segmentation.

## Safe retirement cleanup

For a replacement segmentation workflow, first create an explicit allow-list manifest of only retired code/result/environment roots. Include path, file count, apparent/allocated bytes, mtime, and script/config hashes. Revalidate the allow-list immediately before deletion; reject raw data, parent directories, symlink roots, and wildcard deletion. Run removal on a compute node and verify both post-removal absence and protected raw/data-root presence.
