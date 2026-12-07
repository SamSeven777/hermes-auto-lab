Session notes for Bioinformatics Workflows umbrella

Context:
- User requested a persistent mapping for jupyter_notebooks data to be used in local workflows via lamella gateway. We decided to introduce a class-level umbrella skill to capture this workflow approach and ensure reproducibility across tasks.
- The current session locations include:
  - /home2/s441857/jupyter_notebooks with large AnnData files
  - /home2/s441857/portal_jobs with various job directories
  - Other workspace folders (adata_xenium_HCC_*.h5ad, drawings, etc.)

Decision rationale:
- Create a reusable umbrella skill for bioinformatics workflows to capture best practices, modular design, and reproducibility across HPC and local environments.
- Provide a structured location for references (session notes), templates, and scripts to support reproducible pipelines.

What was added in this session:
- New class-level umbrella skill: bioinformatics-workflows (umbrella level)
- Reference file: references/session-notes.md with session context and data-location awareness

Notes for future maintainers:
- Always link new templates/scripts under this umbrella so downstream tasks can reproduce with a consistent interface.
- Use the references/ files to capture session-specific quirks, data provenance, and environment details.

## TMA regional H5AD → per-sample H5AD splitting

When a regional spatial H5AD was generated from masks assembled from already validated TMA-core rectangles, use one location method rather than adding KNN unnecessarily:

1. Read each core's exact half-open pixel bounds from the stitch `summary.json` and convert y intervals to microns with `experiment.xenium` pixel size.
2. Assign cell centroids by the exact y interval; validate that each assigned centroid lies inside the matching x interval. Fixed global y lines can disagree with region-specific approved bounds and should be audit-only.
3. If vendor nuclear expansion moves a centroid just outside a mask edge, rescue only the unique nearest y interval under a tolerance no larger than the configured expansion distance and only when x is inside that core. Record every rescue; larger or ambiguous gaps fail.
4. Join metadata strictly by `(Region, Row/core_id)`, prefix obs IDs with Region/Row, retain source IDs and raw sparse counts, write one staged H5AD per sample, and reopen every output.
5. Require exact cell conservation, unique sample names, zero x-bound violations, output checksums, metadata snapshot, manifest, validation JSON, and `_SUCCESS` before atomic promotion.
