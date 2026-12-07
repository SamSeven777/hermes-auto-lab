# Core-level Baysor compatibility and segmentation-metrics validation

## Purpose

For completed core-level Baysor outputs, validate technical compatibility before downstream ingestion. Keep this separate from biological interpretation.

## Required checks per core

1. **Assignment CSV contract:** require `transcript_id`, `cell`, and `is_noise` (also retain `gene`, coordinates, and assignment confidence when available). Stream the CSV; count malformed rows, duplicate transcript IDs, noise/unassigned rows, assigned rows, and assignment rate.
2. **Source-QV check:** do **not** treat Baysor `confidence` as Xenium QV. Join assigned `transcript_id` values to raw `transcripts.parquet` and use its `qv` column. Report every retained Baysor cell with zero assigned source transcript at QV >=20.
3. **Polygons:** parse GeoJSON FeatureCollection; compare polygon IDs with `segmentation_cell_stats.csv` cell IDs; report duplicate IDs, stats-only/polygon-only IDs, non-finite coordinates, too-short rings, and zero-area rings. If a topology engine (e.g. Shapely) is absent, label full topology/intersection validation as not assessed rather than claiming valid topology.
4. **Cell metrics:** emit a per-cell table with centroid, Baysor transcript count, assignment-derived transcript count, detected genes, area, density, and per-cell QV>=20 count. Before quantile thresholds, filter non-finite area/density values and report their count; otherwise NaNs contaminate all thresholds.
5. **Technical outlier flags:** use explicit distributional rules (e.g. 1.5×IQR) for small/large area, low/high transcript count, and high density. Treat them as technical review flags, not biological conclusions.
6. **Native Xenium comparison:** filter native `cells.parquet` by approved core centroid bounds and compare available area/transcript-count distributions. Record unavailable fields (native detected-gene/density values may not be in `cells.parquet`).

## Scope guard

Marker incompatibility/coexpression and biological interpretation require a Dada-approved marker program and decision rule. Multimodal-density and neighboring-polygon overlap require explicitly validated spatial tests; do not substitute a loose bounding-box proxy while calling it overlap.

## Execution pattern

- Use a compute-node SLURM array, one task/core, and stage each report directory before atomic promotion.
- Pilot one completed core first; use the pilot to validate schema assumptions and resource use before launching all cores.
- Do not leave partial validation directories after a cancelled/revised run. If an assumption is corrected, remove invalid reports, rerun the pilot, then scale.
