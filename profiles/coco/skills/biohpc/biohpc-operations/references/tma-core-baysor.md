# TMA-core Cellpose-prior Baysor: execution notes

## Core-box approval and provenance

- Keep QC-generated `review_required` rectangle CSVs immutable. Create a distinct `approved` manifest for PI-approved changes and document the exact source edge or numerical rule.
- Rectangles are half-open (`min <= coordinate < max`). If two candidate boxes overlap and the PI chooses one core's edge as the margin, retain that edge exactly and set the neighboring box's facing edge to the same pixel/micron coordinate.
- Preflight every selected region for exact core IDs, approved status, and pairwise non-overlap before generating priors.

## Boundary-crossing Cellpose polygons

- Assign by whole-polygon centroid. Never emit a partial/clipped polygon.
- When the PI explicitly authorizes exclusion, discard the entire centroid-assigned polygon whose envelope crosses its core rectangle; record the count and object IDs in `core_prior_manifest.json`.
- Determine complete polygon envelopes in a first streaming pass, then write priors in a second pass. Do not discover an out-of-box vertex while already writing other vertices from the same object.

## Prior preparation and execution

- Stage each region prior product and promote only when all six core Parquets and the manifest pass checks. If a multi-region driver can fail after promoting an earlier region, either preflight all regions first or use per-region jobs with separate atomic promotion.
- Namespace prior cell IDs as `R<region>_C<core>_<original_id>`.
- Validate a bounded core pilot before scaling: required artifacts non-empty, segmentation assignment rows, equal cell-stat/polygon counts, JSON FeatureCollection parseability, and a non-empty count matrix.
- Do not rerun a technically validated full region merely by default. If consistency requires corewise processing, create a separate approved manifest and preserve both result families as distinct technical products.

## Cellpose QC output preference

For routine TMA-core QC, render only individual `Region_N_Core_M_candidate.png` DAPI-plus-boundary panels and the candidate rectangle CSV. Do not generate overview images, contact sheets, or zoom panels by default. Generate a single high-resolution zoom/candidate plot only for the exact region/core explicitly requested.
