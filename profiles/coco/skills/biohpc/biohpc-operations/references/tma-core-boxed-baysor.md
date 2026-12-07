# TMA-core box approval and Cellpose-prior preparation

## Preserve candidate QC; derive an approved manifest

Cellpose QC core rectangles are read-only candidate products (`status=review_required`). Never edit them in place. When a PI approves a boundary adjustment, create a new approved manifest with:

- source QC path and checksum;
- approver/date and exact rule used;
- changed pixel and micron coordinates;
- intended Regions only (exclude already-completed Regions rather than implying they are approved for a new split workflow);
- half-open interval convention: `min <= coordinate < max`.

## Preflight before writing any canonical prior

For all Regions selected for a split run, validate before any output promotion:

1. exact expected core IDs and `status=approved`;
2. pairwise non-overlap of core rectangles;
3. valid bounds and explicit pixel-to-micron conversion;
4. Cellpose-prior schema and non-empty source inputs.

Stage all derived prior outputs and promote only after every selected Region passes. Do not leave a successful first Region in a canonical result path if a later Region fails validation.

## Polygon containment policy

Assign a Cellpose polygon to a core by its complete-polygon centroid, then evaluate its full vertex envelope against that core's ROI. Never emit a partial polygon. The default is to fail and report boundary-crossing polygon IDs for review. If the PI explicitly directs exclusion, discard the *entire* polygon, record the count and IDs in the per-Region prior manifest, and verify no vertices of that cell were written to any per-core prior.

For each per-core prior, namespace cell IDs globally (`R<region>_C<core>_...`) and preserve a run manifest containing input prior path, approved box manifest/checksum, input-cell count, unassigned-cell count, discarded whole-polygon count/IDs, per-core object counts, and vertex counts.

## Validation before Baysor scaling

Run unit fixtures that cover: box overlap rejection, centroid assignment, global ID prefixing, and whole-polygon exclusion. Then execute one actual core-level Baysor pilot with the exact prior, ROI flags, binary, and output validation before submitting remaining cores.
