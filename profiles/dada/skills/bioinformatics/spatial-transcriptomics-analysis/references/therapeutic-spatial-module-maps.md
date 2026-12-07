# Therapeutic spatial module maps for Xenium

## Use when

A PI requests native-coordinate maps of IFN/STING, cDC1–CD8 chemokine support, cytotoxicity, or comparable panel-supported therapeutic programs.

## Preflight

1. Freeze the cohort/sample list; do not reactivate a previously excluded mouse in the primary cohort merely because it appears in a presentation map.
2. Validate every candidate module against the measured Xenium panel. Write a coverage table with requested, measured, and absent genes. Exclude absent genes explicitly; do not replace them with proxies silently.
3. Preserve raw counts and native sample-specific coordinates. Never concatenate coordinates for spatial smoothing or display.
4. Predeclare that maps are descriptive local transcriptional summaries, not biological replication, ligand–receptor evidence, cytokine secretion, migration, or direct cell-cell signaling.

## Recommended modules


- Type-I IFN: `Stat1`, `Stat2`, `Irf7`, `Irf9`, `Isg15`, `Ifit1`, `Ifit3`, `Oasl2`, `Ifi44`.
- cDC1–CD8 chemokine/support: `Cxcl9`, `Cxcl10`, `Icam1`; label as component expression, not communication.
- Cytotoxic / IFN-gamma effector: `Prf1`, `Gzma`, `Gzmb`, `Ifng`, `Fasl`.

## Deterministic scoring and display

1. From raw counts, calculate per-cell `log1p(CP10K)` values for measured module genes and score each cell as the mean across module genes.
2. In each sample separately, bin cells using native `x,y` into 50×50 µm squares and average scores per occupied grid cell. Preserve `n_cells` for each grid square in the output table.
3. Calculate module-specific colour limits from the 2nd and 98th percentiles across all displayed samples. Share that scale across samples only for the same module. Never compare colours across different module scales.
4. Plot square grid bins at native coordinates with equal aspect, inverted y-axis, hidden ticks, and an external colourbar labeled `mean log1p(CP10K)`.
5. Write PNG + PDF per sample, a long grid-score TSV, coverage TSV, colour-scale JSON, provenance JSON, and `_SUCCESS`.

## QA and validation

- Visual QA should confirm four module titles, figure/sample label, shared tissue footprint among modules, colourbars, non-clipped axes/titles, and hidden ticks. A tick-free figure cannot alone prove y inversion: confirm it from code or axis state.
- White/unplotted grid locations are missing/outside occupied tissue, not zero score.
- Endpoint colours can indicate percentile-limit saturation; direct readers to the grid-score TSV for exact values.
- Verify the Slurm state with `sacct` and require `COMPLETED` plus `ExitCode=0:0` before artifact checks.
- Avoid shadowing imported modules in condensed scripts (e.g. do not reuse `sc` after `import scanpy as sc`). Use clear variable names such as `scale`.
- Use a temporary focused verification script to assert panel coverage, expected sample IDs, positive grid-cell counts, valid scale ranges, figure signatures, and code-level native-coordinate settings.

## Reporting language

Preferred: “spatial component-expression distribution,” “local transcriptional score,” “heterogeneous or focal score pattern,” and “qualitative visual comparison.”

Avoid: “signaling,” “cytokine secretion,” “direct interaction,” “recruitment,” “migration,” and replicated treatment conclusions unless independently supported.
