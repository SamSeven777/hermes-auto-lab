# Xenium Ranger import-segmentation for external masks

## Use case

Use vendor `xeniumranger import-segmentation` when image-first segmentation masks (for example Mesmer) should drive Xenium transcript assignment and secondary analysis. Prefer this over a custom assignment engine when Ranger is available.

## Installation

Xenium Ranger is a self-contained Linux tarball. Install it on a BioHPC compute node into `/work/.../envs/` using a staging directory. Verify the vendor-published checksum, then run both `xeniumranger --version` and `xeniumranger --help` before promotion. Do not embed expiring signed download URLs in canonical scripts, logs, handoffs, or skills.

## Mask contract

`import-segmentation` accepts labeled TIFF or NPY masks for `--cells` and `--nuclei`. For TMA-core results:

1. Build one full Xenium-image-coordinate mask per region and compartment; do not pass independent cropped core masks as if they were global masks.
2. Use the native morphology image height/width and set pixels outside approved cores to label `0`.
3. Offset each core's positive labels so all labels are globally unique per region/compartment.
4. Preserve half-open core bounds and verify no nonzero overlap before writing each core into the global canvas.
5. Keep a core-to-global-label-offset CSV for provenance.
6. Run `xeniumranger import-segmentation --dry` against one assembled region before a real run.

## Preflight

Confirm the Ranger version-specific CLI with `import-segmentation --help`. Capture the Xenium bundle path, cells/nuclei mask checksums, image shape, label totals, mask coordinate units, and Ranger binary version in the run manifest. Run Ranger on a bounded pilot region before scaling.

Check storage through three independent contracts before a real Martian/Ranger run:

1. bytes (`df -h`);
2. inodes (`df -i` or `stat -f`);
3. the invoking user's filesystem-native quota.

On Lustre, generic `quota` may print nothing even when a hard user quota exists; use `lfs quota -u "$USER" <mount>` and distinguish soft quota, hard limit, current blocks, and file count. Ranger creates many small files and may fail despite abundant global free bytes, while a byte-rich filesystem can still be unusable at 100% inode consumption. Do not suppress `MRO_DISK_SPACE_CHECK` when the constraint is real.

When no shared filesystem simultaneously satisfies byte, inode, and user-quota requirements, run the complete pipestance on compute-node-local storage after verifying local capacity/inodes in the job prologue. Keep immutable inputs on shared storage, preserve diagnostics on failure, validate outputs before transfer, and promote only a deliberately low-file-count final product (for example, a validated H5AD and/or a compressed bundle archive) to an approved durable location. Never assume node-local data survives job exit.

## Dtype and execution pitfalls

- Ranger requires NPY/TIFF labels to be `uint16` or `uint32`; signed `int32` masks are rejected during real import even if `--dry` succeeds.
- Generate masks as `uint32` initially. A dtype-only reinterpretation from `int32` to `uint32` is lossless only after verifying all labels are nonnegative and that shape and max label ID are unchanged; log this conversion explicitly.
- `--dry` validates pipeline construction but does not fully exercise every mask-import validation. Retain one real bounded import gate.
- Do not use an unconditional `trap 'rm -rf "$STAGE"' EXIT` around a Ranger run. On failure, preserve or atomically rename the pipestance so stage `_errors`, logs, and the `.mri.tgz` diagnostic archive survive; delete staging only after successful promotion or after diagnostics have been explicitly reviewed.
- A failure in downstream `XR_RELABEL.XR_SUBSAMPLE_TRANSCRIPTS` after mask import/finalization is not itself evidence that transcript-to-mask assignment failed. Separate the completed mask-import stages from downstream Explorer-bundle relabel/subsampling, inspect the retained stage `_errors`, and check scheduler RSS plus runtime bytes/inodes before assigning a cause.
- For maximum-throughput requests on a dedicated node, request `--exclusive --mem=0` and pass `--localcores "$SLURM_CPUS_ON_NODE"`; set Ranger `--localmem` below the scheduler allocation and set a corresponding `--localvmem` ceiling.
- Do not place expiring signed download URLs in canonical scripts, logs, handoffs, or skills.

## Analysis-ready AnnData handoff

A successful Ranger bundle is the vendor-compatible source product; an H5AD is a derived analysis convenience, not a replacement for validating the bundle. To create a raw-count Scanpy/Squidpy handoff:

1. read `cell_feature_matrix.h5` with all feature types retained (`gex_only=False`);
2. require sparse, nonnegative, integer-like counts and unique cell/feature names;
3. read `cells.parquet`, reject null/duplicate cell IDs, and require exact cell-ID set equality with matrix barcodes before reordering metadata to matrix order;
4. populate `obs` with Xenium cell metrics and `obsm["spatial"]` from `x_centroid,y_centroid`, explicitly recording microns;
5. preserve raw counts in `X` and feature metadata such as `gene_ids`, `feature_types`, and `genome`;
6. write to staging, reopen in backed mode, verify dimensions/keys/coordinates, record input/output checksums and software versions, then atomically promote.

When shared storage has severe inode pressure, prefer one validated H5AD per analytical unit or one concatenated H5AD over directory-heavy formats. Do not silently discard controls, normalize counts, filter cells, or merge regions during this technical conversion.