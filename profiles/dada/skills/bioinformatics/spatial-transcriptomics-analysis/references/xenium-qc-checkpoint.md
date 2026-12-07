# Xenium QC checkpoint pattern

## Purpose

Reusable implementation pattern for raw Xenium AnnData intake and initial filtering. It is intentionally technical: do not make biological claims before cell-type annotation and animal-level design review.

## Panel validation

1. Locate each raw-region `gene_panel.json`.
2. Parse `payload.panel` and `payload.targets`.
3. Verify all region panel files are identical by SHA-256 and/or structured equality.
4. Produce a canonical TSV with target type, gene symbol, Ensembl ID, and codeword coverage.
5. Compare every AnnData `var_names` with panel gene targets; explicitly record gene overlap, missing panel targets, and unexpected features.

## Pre-filter raw QC

For each sample independently:

- validate sparse/nonnegative/integer-like `X`, unique obs/var names, and finite `obsm['spatial']`;
- record total counts and genes detected from raw `X`;
- calculate unassigned-codeword and control-probe fractions from raw QC fields;
- summarize cell/nucleus area;
- create per-sample distribution grids as PNG and PDF;
- maintain a table with min, 1st/5th/50th/95th/99th percentiles, and maximum.

Red reference lines must be documented precisely (for example, per-sample median on the displayed scale). Plot title density should be checked visually; if labels overlap, increase height or split grids before requesting review.

## Initial filtering policy

Use a conservative, reviewable rule set. A suitable starting template is:

```json
{
  "min_total_counts": 50,
  "min_detected_genes": 50,
  "max_frac_unassigned": 0.02,
  "max_frac_control_probe": 0.02,
  "min_cell_area_um2": 10.0,
  "min_nucleus_area_um2": 3.0
}
```

These are not universal thresholds. Set them only after inspecting the platform, panel, segmentation, and per-sample distributions. Avoid automatic maximum count/area filtering in tumour spatial data: large tumour/hepatocyte/stromal cells can be real. Always report per-sample retention and criterion-specific failure fractions; criteria overlap, so stacked failure bars do not equal unique removals.

## Checkpoint requirements

For every filtered sample:

- retain raw `X` and copy it to `layers['counts']`;
- preserve `obsm['spatial']` and write a `spatial_native` backup;
- add sample metadata, raw QC metrics, per-criterion failure count, and a pass flag;
- write a distinct H5AD checkpoint;
- reopen each H5AD and verify required layers/fields and that retained cells pass the intended rule.

## BioHPC operational lesson

Before `sbatch`, create the Slurm stdout/stderr parent directory. Slurm opens those paths before the job script itself can `mkdir -p` them. Then validate: job state and exit code with `sacct`; application logs; success markers; analysis tables; figure PNG/PDF existence; and reopened H5AD checkpoints.

## Review gate

After raw QC and after initial filtering, package a concise review index with:

- sample/animal replication statement;
- thresholds and rationale;
- aggregate and per-sample retention;
- QC outliers described technically, not biologically;
- direct PNG/PDF/table paths;
- explicit request for approval before clustering and annotation.
